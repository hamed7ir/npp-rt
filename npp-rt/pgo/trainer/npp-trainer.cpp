// Notepad++ RT PGO trainer (npp-rt\pgo\trainer).
//
// Runs an instrumented notepad++.exe (build.py instr) through as much of the program as it can reach on its own, so
// the profile (<notepad++ folder>\pgo\*.profraw, written when Notepad++ closes) covers far more than a person
// clicking around: files of ~90 languages (lexers, folding, function list, completion), every language of the
// Language menu, the Edit menu's commands, search and replace (the Find dialog and the macro engine), marks and
// bookmarks, encodings and line endings, views, panels and tab bar options, macros, typing, big files, dialogs
// (Preferences pages, Style Configurator themes, Shortcut Mapper, Plugins Admin ...), menus, dark and light mode and
// the colour tones.
//
// Each round is one Notepad++ process with its own fresh settings folder (-settingsDir, -multiInst, -nosession), so
// the user's own settings, session and open Notepad++ are never touched. It talks to Notepad++ with window messages
// only (SendMessage/PostMessage to its windows): menu commands, Scintilla commands, dialog controls, and macros it
// writes into the round's shortcuts.xml. No keyboard or mouse input; the tablet can stay as it is. Message boxes are
// answered "No"/"Cancel" (never saves, never deletes). Copies of the samples are edited and saved, in
// <notepad++ folder>\pgo-work only.
//
//   npp-trainer.exe [--npp <notepad++.exe>] [--samples <folder>] [--rounds dark,light,tones,plugins,start]
//                   [--minutes <per round>] [--quick] [--no-wait] [--no-clipboard]
//
// Built with npp-rt\pgo\trainer\build-trainer.py (ARM32 and x64, rt2.4 clang-cl, static CRT).

#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <commctrl.h>
#include <mmsystem.h>

#include <algorithm>
#include <atomic>
#include <cstdarg>
#include <cstdio>
#include <cstring>
#include <cwchar>
#include <functional>
#include <mutex>
#include <string>
#include <vector>

#include "menuCmdID.h"
#include "Notepad_plus_msgs.h"
#include "Scintilla.h"
#include "FindReplaceDlg_rc.h"
#include "preference_rc.h"
#include "WordStyleDlgRes.h"
#include "ShortcutMapper_rc.h"
#include "pluginsAdminRes.h"
#include "RunMacroDlg_rc.h"
#include "columnEditor_rc.h"
#include "WindowsDlgRc.h"
#include "md5Dlgs_rc.h"

namespace
{
	// resource.h / findCharsInRange_rc.h (not included: they bring IDC_STATIC and friends)
	constexpr int kIdMacro = 20000;              // ID_MACRO: the first macro of shortcuts.xml
	constexpr int kGoLineEdit = 2001;            // ID_GOLINE_EDIT
	constexpr int kGoOffsetRadio = 2008;         // IDC_RADIO_GOTOOFFSET
	constexpr int kGoLineRadio = 2007;           // IDC_RADIO_GOTOLINE
	constexpr int kFindCharNonAscii = 2901;      // IDC_NONASCCI_RADIO
	constexpr int kFindCharNext = 2910;          // ID_FINDCHAR_NEXT
	constexpr int kUdlRename = 20002;            // UserDefineResource.h IDC_RENAME_BUTTON
	constexpr wchar_t kMainClass[] = L"Notepad++ RT";

	// ---------------------------------------------------------------------------------------------------- log ---

	FILE* g_log = nullptr;
	ULONGLONG g_start = 0;

	std::string u8(const std::wstring& w)
	{
		if (w.empty())
			return {};
		const int n = ::WideCharToMultiByte(CP_UTF8, 0, w.c_str(), static_cast<int>(w.size()), nullptr, 0, nullptr, nullptr);
		std::string s(n, '\0');
		::WideCharToMultiByte(CP_UTF8, 0, w.c_str(), static_cast<int>(w.size()), &s[0], n, nullptr, nullptr);
		return s;
	}

	void say(const char* fmt, ...)
	{
		char msg[1600];
		va_list ap;
		va_start(ap, fmt);
		vsnprintf(msg, sizeof msg, fmt, ap);
		va_end(ap);
		const unsigned s = static_cast<unsigned>((::GetTickCount64() - g_start) / 1000);
		char line[1700];
		snprintf(line, sizeof line, "%3u:%02u  %s\n", s / 60, s % 60, msg);
		fputs(line, stdout);
		fflush(stdout);
		if (g_log)
		{
			fputs(line, g_log);
			fflush(g_log);
		}
	}

	// only into the log file (each plugin command before it runs: the log says which one ended Notepad++)
	void note(const char* fmt, ...)
	{
		if (!g_log)
			return;
		char msg[1600];
		va_list ap;
		va_start(ap, fmt);
		vsnprintf(msg, sizeof msg, fmt, ap);
		va_end(ap);
		const unsigned s = static_cast<unsigned>((::GetTickCount64() - g_start) / 1000);
		fprintf(g_log, "%3u:%02u  %s\n", s / 60, s % 60, msg);
		fflush(g_log);
	}

	// -------------------------------------------------------------------------------------------------- files ---

	std::wstring parentOf(const std::wstring& p)
	{
		const size_t i = p.find_last_of(L"\\/");
		return i == std::wstring::npos ? L"." : p.substr(0, i);
	}

	bool isFile(const std::wstring& p)
	{
		const DWORD a = ::GetFileAttributesW(p.c_str());
		return a != INVALID_FILE_ATTRIBUTES && !(a & FILE_ATTRIBUTE_DIRECTORY);
	}

	bool isDir(const std::wstring& p)
	{
		const DWORD a = ::GetFileAttributesW(p.c_str());
		return a != INVALID_FILE_ATTRIBUTES && (a & FILE_ATTRIBUTE_DIRECTORY);
	}

	void makeDirs(const std::wstring& p)
	{
		if (p.size() < 4 || isDir(p))
			return;
		makeDirs(parentOf(p));
		::CreateDirectoryW(p.c_str(), nullptr);
	}

	bool writeBytes(const std::wstring& p, const std::string& b)
	{
		makeDirs(parentOf(p));
		::SetFileAttributesW(p.c_str(), FILE_ATTRIBUTE_NORMAL);
		HANDLE h = ::CreateFileW(p.c_str(), GENERIC_WRITE, 0, nullptr, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
		if (h == INVALID_HANDLE_VALUE)
			return false;
		DWORD w = 0;
		const BOOL ok = ::WriteFile(h, b.data(), static_cast<DWORD>(b.size()), &w, nullptr);
		::CloseHandle(h);
		return ok && w == b.size();
	}

	std::string readBytes(const std::wstring& p)
	{
		std::string b;
		HANDLE h = ::CreateFileW(p.c_str(), GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, nullptr, OPEN_EXISTING, 0, nullptr);
		if (h == INVALID_HANDLE_VALUE)
			return b;
		LARGE_INTEGER size = {};
		if (::GetFileSizeEx(h, &size) && size.QuadPart < (64 << 20))
		{
			b.resize(static_cast<size_t>(size.QuadPart));
			DWORD r = 0;
			if (!b.empty() && (!::ReadFile(h, &b[0], static_cast<DWORD>(b.size()), &r, nullptr) || r != b.size()))
				b.clear();
		}
		::CloseHandle(h);
		return b;
	}

	void listFiles(const std::wstring& dir, std::vector<std::wstring>& out)
	{
		WIN32_FIND_DATAW fd;
		HANDLE f = ::FindFirstFileW((dir + L"\\*").c_str(), &fd);
		if (f == INVALID_HANDLE_VALUE)
			return;
		std::vector<std::wstring> dirs;
		do
		{
			const std::wstring n = fd.cFileName;
			if (n == L"." || n == L"..")
				continue;
			if (fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY)
				dirs.push_back(dir + L"\\" + n);
			else
				out.push_back(dir + L"\\" + n);
		} while (::FindNextFileW(f, &fd));
		::FindClose(f);
		std::sort(dirs.begin(), dirs.end());
		for (const auto& d : dirs)
			listFiles(d, out);
	}

	int copyTree(const std::wstring& from, const std::wstring& to)
	{
		std::vector<std::wstring> files;
		listFiles(from, files);
		int n = 0;
		for (const auto& f : files)
		{
			const std::wstring t = to + f.substr(from.size());
			makeDirs(parentOf(t));
			::SetFileAttributesW(t.c_str(), FILE_ATTRIBUTE_NORMAL);
			if (::CopyFileW(f.c_str(), t.c_str(), FALSE))
				++n;
		}
		return n;
	}

	std::wstring lower(std::wstring s)
	{
		for (auto& c : s)
			c = static_cast<wchar_t>(::towlower(c));
		return s;
	}

	bool endsWith(const std::wstring& s, const wchar_t* tail)
	{
		const size_t n = wcslen(tail);
		return s.size() >= n && lower(s.substr(s.size() - n)) == tail;
	}

	// ---------------------------------------------------------------------------------------- the Notepad++ ---

	struct Proc
	{
		HANDLE h = nullptr;
		DWORD pid = 0;
		HWND main = nullptr;
	};

	Proc N;
	std::wstring g_nppExe, g_nppDir, g_work, g_files, g_samples, g_pgo;
	int g_noAnswer = 0;
	ULONGLONG g_roundEnd = 0;
	bool g_timeUp = false;
	bool g_quick = false;
	bool g_clipboard = true;    // --no-clipboard: none of the commands that put something on the clipboard or take it
	std::mutex g_keepLock;
	std::vector<HWND> g_keep;   // dialogs the current step drives itself (the sweep and the watchdog leave them alone)

	void keep(HWND h)
	{
		std::lock_guard<std::mutex> l(g_keepLock);
		g_keep.push_back(h);
	}

	void keepNone()
	{
		std::lock_guard<std::mutex> l(g_keepLock);
		g_keep.clear();
	}

	bool kept(HWND h)
	{
		std::lock_guard<std::mutex> l(g_keepLock);
		return std::find(g_keep.begin(), g_keep.end(), h) != g_keep.end();
	}

	struct RoundOver {};         // Notepad++ ended or stopped answering

	bool askDump(DWORD ms = 120000);

	bool alive()
	{
		return N.h && ::WaitForSingleObject(N.h, 0) == WAIT_TIMEOUT;
	}

	LRESULT sendTo(HWND h, UINT m, WPARAM w = 0, LPARAM l = 0, UINT ms = 120000)
	{
		if (!alive())
			throw RoundOver{};
		DWORD_PTR r = 0;
		::SetLastError(0);
		if (!::SendMessageTimeoutW(h, m, w, l, SMTO_NORMAL, ms, &r))
		{
			const DWORD e = ::GetLastError();
			if (!alive())
				throw RoundOver{};
			if (e == ERROR_TIMEOUT)
			{
				say("   no answer in %u s (message 0x%X)", ms / 1000, m);
				if (++g_noAnswer >= 3)
				{
					say("   Notepad++ does not answer any more");
					throw RoundOver{};
				}
			}
			return 0;
		}
		return static_cast<LRESULT>(r);
	}

	bool timeLeft()
	{
		return ::GetTickCount64() < g_roundEnd;
	}

	void idle(DWORD ms = 2)
	{
		sendTo(N.main, WM_NULL);
		if (ms)
			::Sleep(ms);
		sendTo(N.main, WM_NULL);
	}

	bool usesClipboard(int id)
	{
		static const int ids[] = { IDM_EDIT_COPY, IDM_EDIT_CUT, IDM_EDIT_PASTE, IDM_EDIT_COPY_BINARY, IDM_EDIT_CUT_BINARY,
			IDM_EDIT_PASTE_BINARY, IDM_EDIT_PASTE_AS_HTML, IDM_EDIT_PASTE_AS_RTF, IDM_EDIT_FULLPATHTOCLIP,
			IDM_EDIT_FILENAMETOCLIP, IDM_EDIT_CURRENTDIRTOCLIP, IDM_EDIT_COPY_ALL_NAMES, IDM_EDIT_COPY_ALL_PATHS,
			IDM_EDIT_COPY_LINK, IDM_TOOL_MD5_GENERATEINTOCLIPBOARD, IDM_TOOL_SHA1_GENERATEINTOCLIPBOARD,
			IDM_TOOL_SHA256_GENERATEINTOCLIPBOARD, IDM_TOOL_SHA512_GENERATEINTOCLIPBOARD, IDM_SEARCH_COPYMARKEDLINES,
			IDM_SEARCH_CUTMARKEDLINES, IDM_SEARCH_PASTEMARKEDLINES, IDM_SEARCH_STYLE1TOCLIP, IDM_SEARCH_STYLE2TOCLIP,
			IDM_SEARCH_STYLE3TOCLIP, IDM_SEARCH_STYLE4TOCLIP, IDM_SEARCH_STYLE5TOCLIP, IDM_SEARCH_ALLSTYLESTOCLIP,
			IDM_SEARCH_MARKEDTOCLIP, IDM_DOCLIST_COPYNAMES, IDM_DOCLIST_COPYPATHS };
		return std::find(std::begin(ids), std::end(ids), id) != std::end(ids);
	}

	void cmd(int id, DWORD ms = 2)
	{
		if (!g_clipboard && usesClipboard(id))
			return;
		sendTo(N.main, WM_COMMAND, id, 0, 300000);
		idle(ms);
	}

	void cmdPost(int id)
	{
		::PostMessageW(N.main, WM_COMMAND, id, 0);
	}

	bool classIs(HWND h, const wchar_t* c)
	{
		wchar_t b[80] = {};
		::GetClassNameW(h, b, 80);
		return ::lstrcmpiW(b, c) == 0;
	}

	std::wstring titleOf(HWND h)
	{
		wchar_t b[256] = {};
		::GetWindowTextW(h, b, 256);   // a window's own title: read without a message
		return b;
	}

	bool ofNpp(HWND h)
	{
		DWORD pid = 0;
		::GetWindowThreadProcessId(h, &pid);
		return pid == N.pid;
	}

	// memory in Notepad++ for the messages that carry pointers the system does not copy (NPPM_*, WM_NOTIFY)
	struct RemoteMem
	{
		void* p = nullptr;
		explicit RemoteMem(size_t n) { p = ::VirtualAllocEx(N.h, nullptr, n, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE); }
		~RemoteMem() { if (p) ::VirtualFreeEx(N.h, p, 0, MEM_RELEASE); }
		RemoteMem(const RemoteMem&) = delete;
		RemoteMem& operator=(const RemoteMem&) = delete;
		bool put(const void* d, size_t n) { SIZE_T w = 0; return p && ::WriteProcessMemory(N.h, p, d, n, &w) && w == n; }
		bool get(void* d, size_t n) { SIZE_T r = 0; return p && ::ReadProcessMemory(N.h, p, d, n, &r) && r == n; }
		LPARAM lp() const { return reinterpret_cast<LPARAM>(p); }
	};

	BOOL CALLBACK collectSci(HWND h, LPARAM lp)
	{
		if (!::IsWindowVisible(h) || !classIs(h, L"Scintilla"))
			return TRUE;
		for (HWND p = ::GetParent(h); p && p != N.main; p = ::GetParent(p))
			if (classIs(p, L"#32770"))
				return TRUE;   // a panel's (document map, search results) or a dialog's
		reinterpret_cast<std::vector<HWND>*>(lp)->push_back(h);
		return TRUE;
	}

	// the edit view that has the current document (main view on the left/top, sub view on the right/bottom)
	HWND sciNow()
	{
		std::vector<HWND> v;
		::EnumChildWindows(N.main, collectSci, reinterpret_cast<LPARAM>(&v));
		if (v.size() <= 1)
			return v.empty() ? nullptr : v[0];
		std::sort(v.begin(), v.end(), [](HWND a, HWND b) {
			RECT ra = {}, rb = {};
			::GetWindowRect(a, &ra);
			::GetWindowRect(b, &rb);
			return ra.left != rb.left ? ra.left < rb.left : ra.top < rb.top;
		});
		RemoteMem m(sizeof(int));
		int view = 0;
		m.put(&view, sizeof view);
		sendTo(N.main, NPPM_GETCURRENTSCINTILLA, 0, m.lp());
		m.get(&view, sizeof view);
		return view == 1 ? v[1] : v[0];
	}

	LRESULT sc(HWND s, UINT m, WPARAM w = 0, LPARAM l = 0)
	{
		return s ? sendTo(s, m, w, l) : 0;
	}

	bool openFile(const std::wstring& path)
	{
		RemoteMem m((path.size() + 1) * sizeof(wchar_t));
		if (!m.put(path.c_str(), (path.size() + 1) * sizeof(wchar_t)))
			return false;
		const LRESULT r = sendTo(N.main, NPPM_DOOPEN, 0, m.lp(), 300000);
		idle();
		return r != 0;
	}

	// typing: characters as WM_CHAR, Enter/Tab/Backspace as WM_KEYDOWN (Scintilla's own key commands, auto-indent)
	void typeText(HWND s, const char* text, DWORD perChar = 1)
	{
		if (!s)
			return;
		int n = 0;
		for (const char* p = text; *p; ++p)
		{
			UINT vk = 0;
			LPARAM scan = 0;
			if (*p == '\n') { vk = VK_RETURN; scan = 0x1C; }
			else if (*p == '\t') { vk = VK_TAB; scan = 0x0F; }
			else if (*p == '\b') { vk = VK_BACK; scan = 0x0E; }
			if (vk)
			{
				::PostMessageW(s, WM_KEYDOWN, vk, 1 | (scan << 16));
				::PostMessageW(s, WM_KEYUP, vk, 1 | (scan << 16) | (3u << 30));
			}
			else
				::PostMessageW(s, WM_CHAR, static_cast<unsigned char>(*p), 1);
			if (perChar)
				::Sleep(perChar);
			if (++n % 12 == 0)
				idle(0);
		}
		idle();
	}

	// ------------------------------------------------------------------------- message boxes and dialogs ---

	struct ChildFind
	{
		const wchar_t* cls;
		HWND found;
	};

	BOOL CALLBACK findChildClass(HWND h, LPARAM lp)
	{
		auto* c = reinterpret_cast<ChildFind*>(lp);
		if (classIs(h, c->cls))
		{
			c->found = h;
			return FALSE;
		}
		return TRUE;
	}

	HWND childOfClass(HWND parent, const wchar_t* cls)
	{
		ChildFind c{ cls, nullptr };
		::EnumChildWindows(parent, findChildClass, reinterpret_cast<LPARAM>(&c));
		return c.found;
	}

	// a message box: a task dialog (Notepad++'s dark message box) or a dialog of only buttons and texts
	bool isBox(HWND h)
	{
		if (!classIs(h, L"#32770"))
			return false;
		if (childOfClass(h, L"DirectUIHWND"))
			return true;
		bool button = false;
		for (HWND c = ::GetWindow(h, GW_CHILD); c; c = ::GetWindow(c, GW_HWNDNEXT))
		{
			if (classIs(c, L"Button"))
			{
				const int id = ::GetDlgCtrlID(c);
				if (id >= IDOK && id <= 11)
					button = true;
			}
			else if (!classIs(c, L"Static"))
				return false;
		}
		return button;
	}

	struct TopFind
	{
		bool boxes;
		std::vector<HWND> v;
	};

	BOOL CALLBACK collectTop(HWND h, LPARAM lp)
	{
		auto* t = reinterpret_cast<TopFind*>(lp);
		if (::IsWindowVisible(h) && ofNpp(h) && classIs(h, L"#32770") && isBox(h) == t->boxes)
			t->v.push_back(h);
		return TRUE;
	}

	std::vector<HWND> topWindows(bool boxes)
	{
		TopFind t{ boxes, {} };
		::EnumWindows(collectTop, reinterpret_cast<LPARAM>(&t));
		return t.v;
	}

	std::atomic<bool> g_watching{ false };
	std::atomic<int> g_boxes{ 0 };

	void answerBox(HWND h, int tries)
	{
		if (childOfClass(h, L"DirectUIHWND"))
		{
			static const int order[] = { IDNO, IDCANCEL, IDOK };
			if (tries < 3)
			{
				DWORD_PTR r = 0;
				::SendMessageTimeoutW(h, TDM_CLICK_BUTTON, order[tries], 0, SMTO_NORMAL, 3000, &r);
			}
			else
				::PostMessageW(h, WM_CLOSE, 0, 0);
			return;
		}
		static const int order[] = { IDNO, IDCANCEL, IDOK, IDIGNORE, IDCONTINUE, IDCLOSE };
		if (tries < 2)
			for (int id : order)
			{
				HWND b = ::GetDlgItem(h, id);
				if (b && ::IsWindowVisible(b) && ::IsWindowEnabled(b))
				{
					::PostMessageW(h, WM_COMMAND, MAKEWPARAM(id, BN_CLICKED), reinterpret_cast<LPARAM>(b));
					return;
				}
			}
		::PostMessageW(h, WM_CLOSE, 0, 0);
	}

	// a dialog no step drives (a plugin's, or one a command opened by the way), up for 3 s: Cancel, close, OK, No
	void closeStray(HWND d, int tries)
	{
		static const int ids[] = { IDCANCEL, 0, IDOK, IDNO };
		const int id = ids[tries % 4];
		if (id)
			::PostMessageW(d, WM_COMMAND, MAKEWPARAM(id, BN_CLICKED), reinterpret_cast<LPARAM>(::GetDlgItem(d, id)));
		else
			::PostMessageW(d, WM_CLOSE, 0, 0);
	}

	// answers every message box that stays up for more than a moment: "No", else "Cancel", else "OK"; closes stray
	// dialogs
	DWORD WINAPI watchdog(void*)
	{
		struct Seen { HWND h; ULONGLONG since; int tries; };
		std::vector<Seen> seen, stray;
		while (g_watching)
		{
			if (N.pid)
			{
				const std::vector<HWND> dialogs = topWindows(false);
				const ULONGLONG at = ::GetTickCount64();
				for (HWND d : dialogs)
				{
					if (kept(d))
						continue;
					auto it = std::find_if(stray.begin(), stray.end(), [d](const Seen& s) { return s.h == d; });
					if (it == stray.end())
					{
						stray.push_back({ d, at, 0 });
						continue;
					}
					if (at - it->since >= 3000 + 3000ull * it->tries && it->tries < 8)
					{
						if (it->tries == 0)
							say("   closing a dialog that came up by itself: \"%s\"", u8(titleOf(d)).c_str());
						closeStray(d, it->tries++);
					}
				}
				stray.erase(std::remove_if(stray.begin(), stray.end(), [&dialogs](const Seen& s) {
					return std::find(dialogs.begin(), dialogs.end(), s.h) == dialogs.end() || kept(s.h); }), stray.end());

				const std::vector<HWND> boxes = topWindows(true);
				const ULONGLONG now = ::GetTickCount64();
				for (HWND b : boxes)
				{
					auto it = std::find_if(seen.begin(), seen.end(), [b](const Seen& s) { return s.h == b; });
					if (it == seen.end())
					{
						seen.push_back({ b, now, 0 });
						continue;
					}
					if (now - it->since >= 600 + 1500ull * it->tries)
					{
						if (it->tries == 0)
						{
							wchar_t text[300] = {};
							HWND st = ::GetDlgItem(b, 0xFFFF);
							if (st)
								::SendMessageTimeoutW(st, WM_GETTEXT, 299, reinterpret_cast<LPARAM>(text), SMTO_NORMAL, 2000, nullptr);
							std::string t = u8(text);
							for (auto& c : t)
								if (c == '\r' || c == '\n')
									c = ' ';
							say("   answered a message box \"%s\": %.160s", u8(titleOf(b)).c_str(), t.c_str());
							++g_boxes;
						}
						answerBox(b, it->tries++);
					}
				}
				seen.erase(std::remove_if(seen.begin(), seen.end(), [&boxes](const Seen& s) {
					return std::find(boxes.begin(), boxes.end(), s.h) == boxes.end(); }), seen.end());
			}
			::Sleep(150);
		}
		return 0;
	}

	bool waitHidden(HWND h, DWORD ms)
	{
		const ULONGLONG t = ::GetTickCount64();
		while (::IsWindow(h) && ::IsWindowVisible(h))
		{
			if (::GetTickCount64() - t > ms || !alive())
				return false;
			::Sleep(50);
		}
		return true;
	}

	bool closeDlg(HWND d)
	{
		if (!d || !::IsWindow(d) || !::IsWindowVisible(d))
			return true;
		::PostMessageW(d, WM_COMMAND, IDCANCEL, 0);
		if (waitHidden(d, 4000))
			return true;
		::PostMessageW(d, WM_CLOSE, 0, 0);
		return waitHidden(d, 4000);
	}

	// after every step: a dialog nobody asked for (or one a step left open) is closed
	void sweep()
	{
		for (HWND d : topWindows(false))
		{
			if (kept(d))
				continue;
			say("   closing a window that stayed open: \"%s\"", u8(titleOf(d)).c_str());
			closeDlg(d);
		}
	}

	struct DlgFind
	{
		int id;
		HWND found;
	};

	BOOL CALLBACK findTopWith(HWND h, LPARAM lp)
	{
		auto* f = reinterpret_cast<DlgFind*>(lp);
		if (::IsWindowVisible(h) && ofNpp(h) && classIs(h, L"#32770") && ::GetDlgItem(h, f->id))
		{
			f->found = h;
			return FALSE;
		}
		return TRUE;
	}

	BOOL CALLBACK findChildWith(HWND h, LPARAM lp)
	{
		auto* f = reinterpret_cast<DlgFind*>(lp);
		if (::IsWindowVisible(h) && classIs(h, L"#32770") && ::GetDlgItem(h, f->id))
		{
			f->found = h;
			return FALSE;
		}
		return TRUE;
	}

	// a visible dialog of Notepad++ with a control of this id: top-level first, then inside the main window
	HWND dlgWith(int id, DWORD ms = 15000)
	{
		const ULONGLONG t = ::GetTickCount64();
		for (;;)
		{
			DlgFind f{ id, nullptr };
			::EnumWindows(findTopWith, reinterpret_cast<LPARAM>(&f));
			if (!f.found)
				::EnumChildWindows(N.main, findChildWith, reinterpret_cast<LPARAM>(&f));
			if (f.found)
			{
				keep(f.found);
				::Sleep(60);
				idle(0);
				return f.found;
			}
			if (!alive())
				throw RoundOver{};
			if (::GetTickCount64() - t > ms)
				return nullptr;
			::Sleep(80);
		}
	}

	void click(HWND d, int id, UINT ms = 300000)
	{
		HWND b = d ? ::GetDlgItem(d, id) : nullptr;
		if (!b)
			return;
		sendTo(d, WM_COMMAND, MAKEWPARAM(id, BN_CLICKED), reinterpret_cast<LPARAM>(b), ms);
		idle();
	}

	void setCheck(HWND d, int id, bool on)
	{
		HWND b = d ? ::GetDlgItem(d, id) : nullptr;
		if (!b)
			return;
		sendTo(b, BM_SETCHECK, on ? BST_CHECKED : BST_UNCHECKED, 0);
		sendTo(d, WM_COMMAND, MAKEWPARAM(id, BN_CLICKED), reinterpret_cast<LPARAM>(b));
		idle();
	}

	void setText(HWND d, int id, const std::wstring& s)
	{
		HWND e = d ? ::GetDlgItem(d, id) : nullptr;
		if (!e)
			return;
		sendTo(e, WM_SETTEXT, 0, reinterpret_cast<LPARAM>(s.c_str()));
		const bool combo = classIs(e, L"ComboBox");
		sendTo(d, WM_COMMAND, MAKEWPARAM(id, combo ? CBN_EDITCHANGE : EN_CHANGE), reinterpret_cast<LPARAM>(e));
		idle();
	}

	int itemCount(HWND d, int id)
	{
		HWND c = d ? ::GetDlgItem(d, id) : nullptr;
		if (!c)
			return 0;
		return static_cast<int>(sendTo(c, classIs(c, L"ComboBox") ? CB_GETCOUNT : LB_GETCOUNT));
	}

	int itemNow(HWND d, int id)
	{
		HWND c = d ? ::GetDlgItem(d, id) : nullptr;
		if (!c)
			return -1;
		return static_cast<int>(sendTo(c, classIs(c, L"ComboBox") ? CB_GETCURSEL : LB_GETCURSEL));
	}

	std::wstring itemText(HWND d, int id, int i)
	{
		HWND c = d ? ::GetDlgItem(d, id) : nullptr;
		if (!c)
			return {};
		const bool combo = classIs(c, L"ComboBox");
		const LRESULT n = sendTo(c, combo ? CB_GETLBTEXTLEN : LB_GETTEXTLEN, i);
		if (n <= 0 || n > 1000)
			return {};
		std::wstring s(static_cast<size_t>(n) + 1, L'\0');
		sendTo(c, combo ? CB_GETLBTEXT : LB_GETTEXT, i, reinterpret_cast<LPARAM>(&s[0]));   // the system copies these
		s.resize(wcslen(s.c_str()));
		return s;
	}

	void pick(HWND d, int id, int i)
	{
		HWND c = d ? ::GetDlgItem(d, id) : nullptr;
		if (!c)
			return;
		const bool combo = classIs(c, L"ComboBox");
		sendTo(c, combo ? CB_SETCURSEL : LB_SETCURSEL, i);
		sendTo(d, WM_COMMAND, MAKEWPARAM(id, combo ? CBN_SELCHANGE : LBN_SELCHANGE), reinterpret_cast<LPARAM>(c), 300000);
		idle();
	}

	// a tab change as the tab control reports it (WM_NOTIFY is not copied between processes: the NMHDR goes into
	// Notepad++'s memory)
	void pickTab(HWND d, HWND tab, int i)
	{
		if (!d || !tab)
			return;
		sendTo(tab, TCM_SETCURSEL, i);
		NMHDR n = {};
		n.hwndFrom = tab;
		n.idFrom = static_cast<UINT_PTR>(::GetDlgCtrlID(tab));
		n.code = static_cast<UINT>(TCN_SELCHANGE);
		RemoteMem m(sizeof n);
		if (m.put(&n, sizeof n))
			sendTo(d, WM_NOTIFY, n.idFrom, m.lp(), 300000);
		idle();
	}

	// ----------------------------------------------------------------------------------------- the round ---

	void step(const char* name, const std::function<void()>& fn)
	{
		if (!alive())
			throw RoundOver{};
		if (g_timeUp)
			return;
		if (::GetTickCount64() >= g_roundEnd)
		{
			say("   the round's time is up: the rest of it is skipped");
			g_timeUp = true;
			return;
		}
		const ULONGLONG t = ::GetTickCount64();
		keepNone();
		fn();
		keepNone();
		sweep();
		say("%-40s %7.1f s", name, (::GetTickCount64() - t) / 1000.0);
	}

	HWND newDoc(int lang)
	{
		cmd(IDM_FILE_NEW);
		if (lang)
			cmd(lang);
		return sciNow();
	}

	// closes the current document without the "save?" question (a new one that was typed into: emptied first)
	void dropDoc()
	{
		HWND s = sciNow();
		sc(s, SCI_CLEARALL);
		sc(s, SCI_SETSAVEPOINT);
		idle(0);
		cmd(IDM_FILE_CLOSE);
	}

	std::vector<std::wstring> samplesIn(const wchar_t* sub)
	{
		std::vector<std::wstring> v;
		listFiles(g_files + L"\\" + sub, v);
		return v;
	}

	// ------------------------------------------------------------------------------------------- the tour ---

	void fileWork(bool deep)
	{
		HWND s = sciNow();
		if (!s)
			return;
		sc(s, SCI_DOCUMENTEND);
		idle(5);
		sc(s, SCI_DOCUMENTSTART);
		for (int i = 0; i < (deep ? 4 : 2); i++)
		{
			sc(s, SCI_PAGEDOWN);
			idle(5);
		}
		sc(s, SCI_GOTOLINE, 3);
		sc(s, SCI_WORDRIGHT);
		sc(s, SCI_WORDRIGHT);
		idle(30);   // smart highlighting of the word at the caret
		if (!deep)
			return;
		cmd(IDM_VIEW_FOLDALL);
		cmd(IDM_VIEW_UNFOLDALL);
		cmd(IDM_SEARCH_GOTOMATCHINGBRACE);
		{
			cmd(IDM_VIEW_FOLD_1);
			cmd(IDM_VIEW_UNFOLD_1);
			sc(s, SCI_GOTOLINE, 1);
			for (int i = 0; i < 3; i++)
				sc(s, SCI_LINEDOWNEXTEND);
			cmd(IDM_EDIT_BLOCK_COMMENT);
			cmd(IDM_EDIT_BLOCK_COMMENT);
			cmd(IDM_EDIT_STREAM_COMMENT);
			cmd(IDM_EDIT_UNDO);
			cmd(IDM_SEARCH_SELECTMATCHINGBRACES);
		}
		sc(s, SCI_GOTOLINE, 5);
		sc(s, SCI_LINEEND);
		typeText(s, "\nre", 1);
		cmd(IDM_EDIT_AUTOCOMPLETE_CURRENTFILE);
		sc(s, SCI_AUTOCCANCEL);
		{
			cmd(IDM_EDIT_AUTOCOMPLETE);
			sc(s, SCI_AUTOCCANCEL);
			typeText(s, "turn(", 1);
			cmd(IDM_EDIT_FUNCCALLTIP);
			sc(s, SCI_CALLTIPCANCEL);
		}
		cmd(IDM_FILE_SAVE);
	}

	// every sample: open, look through, fold, highlight, (every 4th: comment, complete, save), close; until the
	// round's time is up
	void tourSamples(int every, int offset)
	{
		std::vector<std::wstring> files = samplesIn(L"funclist");
		std::vector<std::wstring> more = samplesIn(L"lexilla");
		files.insert(files.end(), more.begin(), more.end());
		int n = 0, opened = 0;
		const ULONGLONG t = ::GetTickCount64();
		for (const auto& f : files)
		{
			if ((n++ + offset) % every)
				continue;
			if (!timeLeft())
			{
				say("   the round's time is up after %d sample files", opened);
				break;
			}
			if (!openFile(f))
				continue;
			++opened;
			fileWork(opened % 4 == 1);
			cmd(IDM_FILE_CLOSE);
		}
		say("   %d sample files, %.0f ms each", opened, opened ? (::GetTickCount64() - t) / static_cast<double>(opened) : 0.0);
	}

	// all the languages of the Language menu on one big C++ file (each lexer and its keyword lists)
	void tourLanguages(bool all)
	{
		if (!openFile(g_files + L"\\gen\\lang.cpp"))
			return;
		HWND s = sciNow();
		cmd(IDM_VIEW_FUNC_LIST);   // hidden: it would parse the whole file again for every language
		for (int id = IDM_LANG_C; id <= IDM_LANG_STTXT && timeLeft(); id += (all ? 1 : 3))
		{
			cmd(id, 5);
			sc(s, SCI_PAGEDOWN);
			idle(5);
		}
		cmd(IDM_VIEW_FUNC_LIST);
		for (int id = IDM_LANG_USER + 1; id <= IDM_LANG_USER + 4; id++)   // the user-defined languages (Markdown ...)
			cmd(id, 5);
		cmd(IDM_LANG_TEXT);
		cmd(IDM_LANG_CPP);
		cmd(IDM_FILE_CLOSE);
	}

	const int kCaseCmds[] = { IDM_EDIT_UPPERCASE, IDM_EDIT_LOWERCASE, IDM_EDIT_PROPERCASE_FORCE, IDM_EDIT_PROPERCASE_BLEND,
		IDM_EDIT_SENTENCECASE_FORCE, IDM_EDIT_SENTENCECASE_BLEND, IDM_EDIT_INVERTCASE, IDM_EDIT_RANDOMCASE };
	const int kLineCmds[] = { IDM_EDIT_TRIMTRAILING, IDM_EDIT_TRIMLINEHEAD, IDM_EDIT_TRIM_BOTH, IDM_EDIT_EOL2WS,
		IDM_EDIT_TRIMALL, IDM_EDIT_TAB2SW, IDM_EDIT_SW2TAB_LEADING, IDM_EDIT_SW2TAB_ALL, IDM_EDIT_REMOVEEMPTYLINES,
		IDM_EDIT_REMOVEEMPTYLINESWITHBLANK, IDM_EDIT_REMOVE_CONSECUTIVE_DUP_LINES, IDM_EDIT_REMOVE_ANY_DUP_LINES,
		IDM_EDIT_SORTLINES_LEXICOGRAPHIC_ASCENDING, IDM_EDIT_SORTLINES_LEXICOGRAPHIC_DESCENDING,
		IDM_EDIT_SORTLINES_LEXICO_CASE_INSENS_ASCENDING, IDM_EDIT_SORTLINES_LEXICO_CASE_INSENS_DESCENDING,
		IDM_EDIT_SORTLINES_INTEGER_ASCENDING, IDM_EDIT_SORTLINES_INTEGER_DESCENDING,
		IDM_EDIT_SORTLINES_DECIMALCOMMA_ASCENDING, IDM_EDIT_SORTLINES_DECIMALCOMMA_DESCENDING,
		IDM_EDIT_SORTLINES_DECIMALDOT_ASCENDING, IDM_EDIT_SORTLINES_DECIMALDOT_DESCENDING,
		IDM_EDIT_SORTLINES_LOCALE_ASCENDING, IDM_EDIT_SORTLINES_LOCALE_DESCENDING,
		IDM_EDIT_SORTLINES_LENGTH_ASCENDING, IDM_EDIT_SORTLINES_LENGTH_DESCENDING,
		IDM_EDIT_SORTLINES_RANDOMLY, IDM_EDIT_SORTLINES_REVERSE_ORDER, IDM_EDIT_JOIN_LINES, IDM_EDIT_SPLIT_LINES,
		IDM_EDIT_INS_TAB, IDM_EDIT_RMV_TAB, IDM_EDIT_BLOCK_COMMENT, IDM_EDIT_BLOCK_COMMENT_SET,
		IDM_EDIT_BLOCK_UNCOMMENT, IDM_EDIT_STREAM_COMMENT, IDM_EDIT_STREAM_UNCOMMENT, IDM_EDIT_REDACT_SELECTION };
	const int kCaretCmds[] = { IDM_EDIT_DUP_LINE, IDM_EDIT_TRANSPOSE_LINE, IDM_EDIT_LINE_UP, IDM_EDIT_LINE_DOWN,
		IDM_EDIT_BLANKLINEABOVECURRENT, IDM_EDIT_BLANKLINEBELOWCURRENT, IDM_EDIT_INSERT_DATETIME_SHORT,
		IDM_EDIT_INSERT_DATETIME_LONG, IDM_EDIT_INSERT_DATETIME_CUSTOMIZED, IDM_EDIT_COPY, IDM_EDIT_PASTE,
		IDM_EDIT_CUT, IDM_EDIT_PASTE, IDM_EDIT_COPY_BINARY, IDM_EDIT_PASTE_BINARY, IDM_EDIT_PASTE_AS_HTML,
		IDM_EDIT_PASTE_AS_RTF, IDM_EDIT_FULLPATHTOCLIP, IDM_EDIT_FILENAMETOCLIP, IDM_EDIT_CURRENTDIRTOCLIP,
		IDM_EDIT_COPY_ALL_NAMES, IDM_EDIT_COPY_ALL_PATHS, IDM_EDIT_BEGINENDSELECT, IDM_EDIT_BEGINENDSELECT,
		IDM_EDIT_BEGINENDSELECT_COLUMNMODE, IDM_EDIT_BEGINENDSELECT_COLUMNMODE, IDM_EDIT_TOGGLEREADONLY,
		IDM_EDIT_TOGGLEREADONLY, IDM_EDIT_SETREADONLYFORALLDOCS, IDM_EDIT_CLEARREADONLYFORALLDOCS,
		IDM_SEARCH_VOLATILE_FINDNEXT, IDM_SEARCH_VOLATILE_FINDPREV, IDM_SEARCH_SETANDFINDNEXT, IDM_SEARCH_SETANDFINDPREV,
		IDM_SEARCH_FINDNEXT, IDM_SEARCH_FINDPREV, IDM_SEARCH_GOTONEXTFOUND, IDM_SEARCH_GOTOPREVFOUND };
	const int kWordCmds[] = { IDM_EDIT_MULTISELECTALL, IDM_EDIT_MULTISELECTALLMATCHCASE, IDM_EDIT_MULTISELECTALLWHOLEWORD,
		IDM_EDIT_MULTISELECTALLMATCHCASEWHOLEWORD, IDM_EDIT_MULTISELECTNEXT, IDM_EDIT_MULTISELECTNEXTMATCHCASE,
		IDM_EDIT_MULTISELECTNEXTWHOLEWORD, IDM_EDIT_MULTISELECTNEXTMATCHCASEWHOLEWORD, IDM_EDIT_MULTISELECTUNDO,
		IDM_EDIT_MULTISELECTSSKIP, IDM_TOOL_MD5_GENERATEINTOCLIPBOARD, IDM_TOOL_SHA1_GENERATEINTOCLIPBOARD,
		IDM_TOOL_SHA256_GENERATEINTOCLIPBOARD, IDM_TOOL_SHA512_GENERATEINTOCLIPBOARD };

	void selectLines(HWND s, int from, int count)
	{
		sc(s, SCI_GOTOLINE, from);
		for (int i = 0; i < count; i++)
			sc(s, SCI_LINEDOWNEXTEND);
	}

	void selectWord(HWND s, int line)
	{
		sc(s, SCI_GOTOLINE, line);
		sc(s, SCI_WORDRIGHT);
		sc(s, SCI_WORDRIGHTENDEXTEND);
		idle(0);
	}

	// the Edit menu: case, lines, sorting, comments, clipboard, multi-select, marks and bookmarks
	void tourEdit(bool all)
	{
		if (!openFile(g_files + L"\\gen\\lines.txt"))
			return;
		HWND s = sciNow();
		for (int id : kCaseCmds)
		{
			sc(s, SCI_SELECTALL);
			cmd(id);
			cmd(IDM_EDIT_UNDO);
		}
		cmd(IDM_LANG_CPP);
		for (int id : kLineCmds)
		{
			if (id == IDM_EDIT_JOIN_LINES || id == IDM_EDIT_SPLIT_LINES || id == IDM_EDIT_REDACT_SELECTION)
				selectLines(s, 10, 6);
			else
				sc(s, SCI_SELECTALL);
			cmd(id);
			cmd(IDM_EDIT_UNDO);
			if (!all && id == IDM_EDIT_SORTLINES_INTEGER_DESCENDING)
				break;
		}
		for (int id : kCaretCmds)
		{
			selectWord(s, 40);
			cmd(id);
		}
		for (int id : kWordCmds)
		{
			selectWord(s, 60);
			cmd(id);
			sc(s, SCI_CANCEL);
		}
		// style tokens (Mark All - Using 1st..5th Style), markers, copying styled text
		for (int i = 0; i < 5; i++)
		{
			selectWord(s, 20 + 7 * i);
			cmd(IDM_SEARCH_MARKALLEXT1 + 2 * i);
			selectWord(s, 90 + i);
			cmd(IDM_SEARCH_MARKONEEXT1 + i);
		}
		for (int id = IDM_SEARCH_GOPREVMARKER1; id <= IDM_SEARCH_GONEXTMARKER_DEF; id++)
			cmd(id);
		for (int id = IDM_SEARCH_STYLE1TOCLIP; id <= IDM_SEARCH_MARKEDTOCLIP; id++)
			cmd(id);
		for (int i = 0; i < 5; i++)
			cmd(IDM_SEARCH_UNMARKALLEXT1 + 2 * i);
		cmd(IDM_SEARCH_CLEARALLMARKS);
		// bookmarks
		for (int line = 5; line < 200; line += 13)
		{
			sc(s, SCI_GOTOLINE, line);
			cmd(IDM_SEARCH_TOGGLE_BOOKMARK, 0);
		}
		for (int i = 0; i < 6; i++)
			cmd(i % 2 ? IDM_SEARCH_PREV_BOOKMARK : IDM_SEARCH_NEXT_BOOKMARK, 0);
		cmd(IDM_SEARCH_COPYMARKEDLINES);
		cmd(IDM_SEARCH_CUTMARKEDLINES);
		cmd(IDM_EDIT_UNDO);
		cmd(IDM_SEARCH_INVERSEMARKS);
		cmd(IDM_SEARCH_DELETEMARKEDLINES);
		cmd(IDM_EDIT_UNDO);
		cmd(IDM_SEARCH_DELETEUNMARKEDLINES);
		cmd(IDM_EDIT_UNDO);
		sc(s, SCI_DOCUMENTEND);
		cmd(IDM_SEARCH_PASTEMARKEDLINES);
		cmd(IDM_SEARCH_CLEAR_BOOKMARKS);
		// change history
		for (int i = 0; i < 4; i++)
			cmd(i % 2 ? IDM_SEARCH_CHANGED_PREV : IDM_SEARCH_CHANGED_NEXT, 0);
		// hidden lines
		selectLines(s, 30, 5);
		cmd(IDM_VIEW_HIDELINES);
		for (int i = 0; i < 20; i++)
			cmd(IDM_EDIT_UNDO, 0);
		cmd(IDM_SEARCH_CLEAR_CHANGE_HISTORY);
		cmd(IDM_FILE_SAVE);
		cmd(IDM_FILE_CLOSE);
	}

	// search and replace: the macros of shortcuts.xml (the macro engine's search) and the Find dialog itself
	void tourSearch(int macros)
	{
		openFile(g_files + L"\\misc\\Notepad_plus.cpp");
		openFile(g_files + L"\\gen\\big.log");
		for (int m = 0; m < macros; m++)
		{
			cmd(kIdMacro + m, 30);
			if (m == 1)
				openFile(g_files + L"\\misc\\Notepad_plus.cpp");
		}
		HWND s = sciNow();
		sc(s, SCI_DOCUMENTSTART);

		cmdPost(IDM_SEARCH_FIND);
		HWND f = dlgWith(IDFINDWHAT);
		if (f)
		{
			setCheck(f, IDNORMAL, true);
			setCheck(f, IDREGEXP, false);
			setCheck(f, IDEXTENDED, false);
			setCheck(f, IDWRAP, true);
			setText(f, IDFINDWHAT, L"return");
			click(f, IDCCOUNTALL);
			for (int i = 0; i < 6; i++)
				click(f, IDOK);
			click(f, IDC_FINDALL_CURRENTFILE);
			setCheck(f, IDMATCHCASE, true);
			setCheck(f, IDWHOLEWORD, true);
			click(f, IDC_FINDALL_OPENEDFILES);
			setCheck(f, IDMATCHCASE, false);
			setCheck(f, IDWHOLEWORD, false);
			setCheck(f, IDNORMAL, false);
			setCheck(f, IDREGEXP, true);
			for (const wchar_t* re : { L"\\b(\\w+)\\s+\\1\\b", L"^\\s*//.*$", L"(?i)(error|warn)\\w*", L"\\d{2,}[:.]\\d+",
					L"(?<=\\()\\w+(?=\\))" })
			{
				setText(f, IDFINDWHAT, re);
				click(f, IDCCOUNTALL);
				click(f, IDOK);
			}
			click(f, IDC_FINDALL_CURRENTFILE);
			setCheck(f, IDREGEXP, false);
			setCheck(f, IDEXTENDED, true);
			setText(f, IDFINDWHAT, L"\\t");
			click(f, IDCCOUNTALL);
			setCheck(f, IDEXTENDED, false);
			setCheck(f, IDNORMAL, true);
		}
		cmdPost(IDM_SEARCH_REPLACE);
		f = dlgWith(IDREPLACEWITH);
		if (f)
		{
			setText(f, IDFINDWHAT, L"if (");
			setText(f, IDREPLACEWITH, L"if  (");
			click(f, IDREPLACE);
			click(f, IDREPLACE);
			click(f, IDREPLACEALL);
			cmd(IDM_EDIT_UNDO);
			setCheck(f, IDNORMAL, false);
			setCheck(f, IDREGEXP, true);
			setText(f, IDFINDWHAT, L"(\\w+)->(\\w+)");
			setText(f, IDREPLACEWITH, L"\\2.\\1");
			click(f, IDREPLACEALL);
			cmd(IDM_EDIT_UNDO);
			selectLines(s, 100, 60);
			setCheck(f, IDC_IN_SELECTION_CHECK, true);
			click(f, IDREPLACEALL);
			cmd(IDM_EDIT_UNDO);
			setCheck(f, IDC_IN_SELECTION_CHECK, false);
			click(f, IDD_FINDREPLACE_SWAP_BUTTON);
			click(f, IDD_FINDREPLACE_SWAP_BUTTON);
			setCheck(f, IDREGEXP, false);
			setCheck(f, IDNORMAL, true);
		}
		cmdPost(IDM_SEARCH_MARK);
		f = dlgWith(IDC_MARKLINE_CHECK);
		if (f)
		{
			setText(f, IDFINDWHAT, L"Buffer");
			setCheck(f, IDC_MARKLINE_CHECK, true);
			setCheck(f, IDC_PURGE_CHECK, true);
			click(f, IDCMARKALL);
			if (g_clipboard)
				click(f, IDC_COPY_MARKED_TEXT);
			setText(f, IDFINDWHAT, L"_pEditView");
			setCheck(f, IDC_PURGE_CHECK, false);
			click(f, IDCMARKALL);
			click(f, IDC_CLEAR_ALL);
			setCheck(f, IDC_MARKLINE_CHECK, false);
		}
		cmdPost(IDM_SEARCH_FINDINFILES);
		f = dlgWith(IDD_FINDINFILES_DIR_COMBO);
		if (f)
		{
			setText(f, IDFINDWHAT, L"function");
			setText(f, IDD_FINDINFILES_DIR_COMBO, g_files);
			setText(f, IDD_FINDINFILES_FILTERS_COMBO, L"*.*");
			setCheck(f, IDD_FINDINFILES_RECURSIVE_CHECK, true);
			click(f, IDD_FINDINFILES_FIND_BUTTON, 600000);
			setText(f, IDD_FINDINFILES_FILTERS_COMBO, L"*.c *.cpp *.cxx *.h !*.log");
			setText(f, IDFINDWHAT, L"include");
			click(f, IDD_FINDINFILES_FIND_BUTTON, 600000);
		}
		if (f)
			closeDlg(f);
		cmd(IDM_FOCUS_ON_FOUND_RESULTS);
		for (int i = 0; i < 5; i++)
			cmd(i % 2 ? IDM_SEARCH_GOTOPREVFOUND : IDM_SEARCH_GOTONEXTFOUND);

		// incremental search bar
		cmd(IDM_SEARCH_FINDINCREMENT);
		if (HWND inc = dlgWith(IDC_INCFINDTEXT, 3000))
		{
			for (const wchar_t* t : { L"r", L"re", L"ret", L"retu", L"return" })
				setText(inc, IDC_INCFINDTEXT, t);
			for (int i = 0; i < 4; i++)
				click(inc, IDC_INCFINDNXTOK);
			click(inc, IDC_INCFINDPREVOK);
			setCheck(inc, IDC_INCFINDHILITEALL, true);
			setCheck(inc, IDC_INCFINDMATCHCASE, true);
			setCheck(inc, IDC_INCFINDHILITEALL, false);
			setCheck(inc, IDC_INCFINDMATCHCASE, false);
			cmd(IDM_SEARCH_FINDINCREMENT);
		}
		// Find characters in range, Go to line
		cmdPost(IDM_SEARCH_FINDCHARINRANGE);
		if (HWND fc = dlgWith(kFindCharNext, 5000))
		{
			setCheck(fc, kFindCharNonAscii, true);
			click(fc, kFindCharNext);
			click(fc, kFindCharNext);
			closeDlg(fc);
		}
		cmdPost(IDM_SEARCH_GOTOLINE);
		if (HWND g = dlgWith(kGoLineEdit, 5000))
		{
			setText(g, kGoLineEdit, L"120");
			click(g, IDOK);
			cmdPost(IDM_SEARCH_GOTOLINE);
			if ((g = dlgWith(kGoLineEdit, 5000)) != nullptr)
			{
				setCheck(g, kGoOffsetRadio, true);
				setText(g, kGoLineEdit, L"5000");
				click(g, IDOK);
				cmdPost(IDM_SEARCH_GOTOLINE);
				if ((g = dlgWith(kGoLineEdit, 5000)) != nullptr)
				{
					setCheck(g, kGoLineRadio, true);
					closeDlg(g);
				}
			}
		}
		cmd(IDM_FILE_SAVEALL);
		cmd(IDM_FILE_CLOSEALL);
	}

	// encodings: detection when opening, reinterpreting in every character set, converting, saving, line endings
	void tourEncodings(bool all)
	{
		const std::vector<std::wstring> files = samplesIn(L"enc");
		int n = 0;
		for (const auto& f : files)
		{
			if (!openFile(f))
				continue;
			HWND s = sciNow();
			sc(s, SCI_DOCUMENTEND);
			idle(0);
			if (n++ == 0 || all)
				for (int id = IDM_FORMAT_ENCODE; id <= IDM_FORMAT_ENCODE_END; id += (all ? 3 : 7))
					cmd(id, 5);   // the document is not modified: each reloads it in that character set
			cmd(IDM_FORMAT_AS_UTF_8);
		}
		cmd(IDM_FILE_CLOSEALL);
		// conversions and saving in each encoding and line ending (on copies)
		for (const auto& f : files)
		{
			if (n-- <= 0 || !openFile(f))
				break;
			static const int conv[] = { IDM_FORMAT_CONV2_UTF_8, IDM_FORMAT_CONV2_AS_UTF_8, IDM_FORMAT_CONV2_UTF_16LE,
				IDM_FORMAT_CONV2_UTF_16BE, IDM_FORMAT_CONV2_ANSI, IDM_FORMAT_TOUNIX, IDM_FORMAT_TOMAC, IDM_FORMAT_TODOS };
			for (int id : conv)
			{
				cmd(id);
				cmd(IDM_FILE_SAVE);
			}
			cmd(IDM_FORMAT_UTF_16LE);
			cmd(IDM_FORMAT_UTF_8);
			cmd(IDM_FORMAT_ANSI);
			cmd(IDM_FILE_SAVE);
			cmd(IDM_FILE_RELOAD);
			cmd(IDM_FILE_CLOSE);
			if (!all)
				break;
		}
	}

	// big files: a 5 MB log, long lines with wrapping, a big JSON
	void tourBig()
	{
		if (openFile(g_files + L"\\gen\\big.log"))
		{
			HWND s = sciNow();
			sc(s, SCI_DOCUMENTEND);
			idle();
			for (int i = 0; i < 15; i++)
			{
				sc(s, SCI_PAGEUP);
				idle(5);
			}
			selectWord(s, 4000);
			cmd(IDM_SEARCH_MARKALLEXT1);
			cmd(IDM_SEARCH_UNMARKALLEXT1);
			sc(s, SCI_SELECTALL);
			cmd(IDM_EDIT_SORTLINES_LEXICOGRAPHIC_ASCENDING);
			cmd(IDM_EDIT_UNDO);
			cmd(IDM_VIEW_WRAP);
			sc(s, SCI_DOCUMENTSTART);
			for (int i = 0; i < 6; i++)
				sc(s, SCI_PAGEDOWN);
			cmd(IDM_VIEW_WRAP);
			cmd(IDM_VIEW_DOC_MAP);
			for (int i = 0; i < 6; i++)
			{
				sc(s, SCI_PAGEDOWN);
				idle(10);
			}
			cmd(IDM_VIEW_DOC_MAP);
			cmd(IDM_FILE_CLOSE);
		}
		if (openFile(g_files + L"\\gen\\longlines.txt"))
		{
			HWND s = sciNow();
			cmd(IDM_VIEW_WRAP);
			for (int i = 0; i < 8; i++)
				sc(s, SCI_PAGEDOWN);
			cmd(IDM_VIEW_WRAP_SYMBOL);
			cmd(IDM_VIEW_WRAP_SYMBOL);
			cmd(IDM_VIEW_WRAP);
			sc(s, SCI_LINEEND);
			cmd(IDM_FILE_CLOSE);
		}
		if (openFile(g_files + L"\\gen\\big.json"))
		{
			HWND s = sciNow();
			cmd(IDM_VIEW_FOLDALL);
			cmd(IDM_VIEW_UNFOLDALL);
			for (int l = 1; l <= 4; l++)
			{
				cmd(IDM_VIEW_FOLD + l);
				cmd(IDM_VIEW_UNFOLD + l);
			}
			sc(s, SCI_DOCUMENTEND);
			cmd(IDM_FILE_CLOSE);
		}
	}

	const int kToggles[] = { IDM_VIEW_WRAP, IDM_VIEW_ALL_CHARACTERS, IDM_VIEW_TAB_SPACE, IDM_VIEW_EOL, IDM_VIEW_NPC,
		IDM_VIEW_NPC_CCUNIEOL, IDM_VIEW_INDENT_GUIDE, IDM_VIEW_WRAP_SYMBOL, IDM_VIEW_POSTIT, IDM_VIEW_DISTRACTIONFREE,
		IDM_VIEW_FULLSCREENTOGGLE, IDM_VIEW_ALWAYSONTOP, IDM_VIEW_DOC_MAP, IDM_VIEW_DOCLIST, IDM_VIEW_FUNC_LIST,
		IDM_VIEW_FILEBROWSER, IDM_VIEW_PROJECT_PANEL_1, IDM_VIEW_PROJECT_PANEL_2, IDM_VIEW_PROJECT_PANEL_3,
		IDM_EDIT_CHAR_PANEL, IDM_EDIT_CLIPBOARDHISTORY_PANEL };   // margins, tab bar and toolbar: Preferences pages

	// views, panels, tab bar, toolbar, two views, window sizes
	void tourViews(bool all)
	{
		std::vector<std::wstring> files = samplesIn(L"lexilla");
		int opened = 0;
		for (size_t i = 0; i < files.size() && opened < (all ? 40 : 15); i += 5)
			if (openFile(files[i]))
				++opened;
		openFile(g_files + L"\\misc\\Notepad_plus.cpp");
		HWND s = sciNow();
		for (int id : kToggles)
		{
			cmd(id, 30);
			sc(s, SCI_PAGEDOWN);
			cmd(id, 10);
		}
		for (int i = 0; i < 4; i++)
			cmd(IDM_VIEW_ZOOMIN, 10);
		for (int i = 0; i < 6; i++)
			cmd(IDM_VIEW_ZOOMOUT, 10);
		cmd(IDM_VIEW_ZOOMRESTORE);
		cmd(IDM_VIEW_FOLDALL);
		for (int l = 1; l <= 8; l++)
			cmd(IDM_VIEW_UNFOLD + l, 5);
		for (int l = 8; l >= 1; l--)
			cmd(IDM_VIEW_FOLD + l, 5);
		cmd(IDM_VIEW_UNFOLDALL);
		sc(s, SCI_GOTOLINE, 200);
		cmd(IDM_VIEW_FOLD_CURRENT);
		cmd(IDM_VIEW_UNFOLD_CURRENT);
		// the folder of the current file as workspace
		cmd(IDM_FILE_CONTAININGFOLDERASWORKSPACE, 200);
		cmd(IDM_VIEW_SWITCHTO_FILEBROWSER);
		cmd(IDM_VIEW_FILEBROWSER);
		// two views
		cmd(IDM_VIEW_CLONE_TO_ANOTHER_VIEW, 50);
		cmd(IDM_VIEW_SYNSCROLLV);
		cmd(IDM_VIEW_SYNSCROLLH);
		s = sciNow();
		for (int i = 0; i < 5; i++)
			sc(s, SCI_PAGEDOWN);
		cmd(IDM_VIEW_SYNSCROLLV);
		cmd(IDM_VIEW_SYNSCROLLH);
		cmd(IDM_VIEW_SWITCHTO_OTHER_VIEW);
		cmd(IDM_VIEW_TAB_PREV);
		cmd(IDM_VIEW_GOTO_ANOTHER_VIEW, 50);
		cmd(IDM_VIEW_SWITCHTO_OTHER_VIEW);
		cmd(IDM_VIEW_GOTO_ANOTHER_VIEW, 50);
		cmd(IDM_VIEW_SWITCHTO_OTHER_VIEW);
		cmd(IDM_FILE_CLOSEALL_BUT_CURRENT);
		cmd(IDM_VIEW_SWITCHTO_OTHER_VIEW);
		// tabs
		for (int id : { IDM_VIEW_TAB_NEXT, IDM_VIEW_TAB_NEXT, IDM_VIEW_TAB_PREV, IDM_VIEW_TAB1, IDM_VIEW_TAB5, IDM_VIEW_TAB9,
				IDM_VIEW_TAB_START, IDM_VIEW_TAB_END, IDM_VIEW_TAB_MOVEFORWARD, IDM_VIEW_TAB_MOVEBACKWARD,
				IDM_VIEW_TAB_COLOUR_1, IDM_VIEW_TAB_COLOUR_2, IDM_VIEW_TAB_COLOUR_3, IDM_VIEW_TAB_COLOUR_4,
				IDM_VIEW_TAB_COLOUR_5, IDM_VIEW_TAB_COLOUR_NONE, IDM_PINTAB, IDM_PINTAB, IDM_WINDOW_SORT_FN_ASC,
				IDM_WINDOW_SORT_FN_DSC, IDM_WINDOW_SORT_FP_ASC, IDM_WINDOW_SORT_FP_DSC, IDM_WINDOW_SORT_FT_ASC,
				IDM_WINDOW_SORT_FT_DSC, IDM_WINDOW_SORT_FS_ASC, IDM_WINDOW_SORT_FS_DSC, IDM_WINDOW_SORT_FD_ASC,
				IDM_WINDOW_SORT_FD_DSC })
			cmd(id, 10);
		// the Windows dialog
		cmdPost(IDM_WINDOW_WINDOWS);
		if (HWND w = dlgWith(IDC_WINDOWS_LIST, 5000))
		{
			click(w, IDC_WINDOWS_SORT);
			closeDlg(w);
		}
		cmd(IDM_VIEW_TAB5);
		cmd(IDM_FILE_CLOSEALL_TOLEFT);
		cmd(IDM_FILE_CLOSEALL_TORIGHT);
		for (int i = 0; i < 3; i++)
			cmd(IDM_FILE_RESTORELASTCLOSEDFILE);
		cmd(IDM_FILE_CLOSEALL_UNCHANGED);
		cmd(IDM_FILE_CLOSEALL_BUT_PINNED);
		// summary (a message box), monitoring (tail -f)
		cmdPost(IDM_VIEW_SUMMARY);
		::Sleep(1500);
		idle();
		openFile(g_files + L"\\gen\\lines.txt");
		cmd(IDM_VIEW_MONITORING, 300);
		cmd(IDM_VIEW_MONITORING);
		// window sizes
		::ShowWindow(N.main, SW_RESTORE);
		idle(100);
		::SetWindowPos(N.main, nullptr, 40, 40, 760, 560, SWP_NOZORDER | SWP_NOACTIVATE);
		idle(100);
		::SetWindowPos(N.main, nullptr, 20, 20, 1100, 720, SWP_NOZORDER | SWP_NOACTIVATE);
		idle(100);
		::ShowWindow(N.main, SW_MINIMIZE);
		idle(200);
		::ShowWindow(N.main, SW_RESTORE);
		idle(100);
		::ShowWindow(N.main, SW_MAXIMIZE);
		idle(100);
		cmd(IDM_FILE_CLOSEALL);
	}

	// macros: record, play, play many times (the Run a Macro Multiple Times dialog)
	void tourMacros()
	{
		HWND s = newDoc(IDM_LANG_TEXT);
		typeText(s, "macro line one\n");
		cmd(IDM_MACRO_STARTRECORDINGMACRO);
		typeText(s, "abc def 123\n");
		cmd(IDM_EDIT_DUP_LINE);
		cmd(IDM_EDIT_UPPERCASE);
		sc(s, SCI_HOME);
		sc(s, SCI_WORDRIGHTEXTEND);
		cmd(IDM_EDIT_LOWERCASE);
		sc(s, SCI_LINEEND);
		cmd(IDM_MACRO_STOPRECORDINGMACRO);
		for (int i = 0; i < 4; i++)
			cmd(IDM_MACRO_PLAYBACKRECORDEDMACRO);
		cmdPost(IDM_MACRO_RUNMULTIMACRODLG);
		if (HWND m = dlgWith(IDC_M_RUN_TIMES, 5000))
		{
			setCheck(m, IDC_M_RUN_MULTI, true);
			setText(m, IDC_M_RUN_TIMES, L"25");
			click(m, IDOK);
			closeDlg(m);
		}
		dropDoc();
	}

	// typing into new documents: C++, HTML, Python, JSON (auto-indent, auto-close, completion lists, call tips)
	void tourTyping(bool all)
	{
		HWND s = newDoc(IDM_LANG_CPP);
		typeText(s,
			"#include <vector>\n#include <string>\n\n// a small class to type\nclass Counter\n{\npublic:\n"
			"explicit Counter(int start) : value(start) {}\nint next() { return ++value; }\nprivate:\nint value;\n};\n\n"
			"int main(int argc, char* argv[])\n{\nstd::vector<std::string> names = { \"alpha\", \"beta\", \"gamma\" };\n"
			"Counter c(argc);\nfor (const auto& n : names)\n{\nif (n.size() > 4)\nc.next();\n}\nreturn c.next();\n}\n");
		sc(s, SCI_SELECTALL);
		cmd(IDM_EDIT_BLOCK_COMMENT);
		cmd(IDM_EDIT_BLOCK_COMMENT);
		dropDoc();
		if (!all)
			return;
		s = newDoc(IDM_LANG_HTML);
		typeText(s,
			"<!DOCTYPE html>\n<html>\n<head>\n<title>typed</title>\n<style>body { color: #333; }</style>\n</head>\n<body>\n"
			"<p class=\"x\">Hello <b>world</b></p>\n<script>var a = [1, 2, 3]; function f(x) { return x * 2; }</script>\n"
			"</body>\n</html>\n");
		dropDoc();
		s = newDoc(IDM_LANG_PYTHON);
		typeText(s,
			"def fib(n):\nif n < 2:\nreturn n\nreturn fib(n - 1) + fib(n - 2)\n\nclass Point:\ndef __init__(self, x, y):\n"
			"self.x = x\nself.y = y\n\nprint(fib(10), Point(1, 2).x)\n");
		dropDoc();
		s = newDoc(IDM_LANG_JSON);
		typeText(s, "{\n\"name\": \"npp\",\n\"list\": [1, 2, 3],\n\"nested\": { \"a\": true, \"b\": null }\n}\n");
		dropDoc();
	}

	void togglePage(HWND page)
	{
		struct Btn { HWND h; int id; bool radio; bool group; };
		std::vector<Btn> b;
		for (HWND c = ::GetWindow(page, GW_CHILD); c; c = ::GetWindow(c, GW_HWNDNEXT))
		{
			if (!classIs(c, L"Button") || !::IsWindowVisible(c) || !::IsWindowEnabled(c))
				continue;
			const LONG st = ::GetWindowLongW(c, GWL_STYLE);
			const LONG type = st & BS_TYPEMASK;
			const bool box = type == BS_CHECKBOX || type == BS_AUTOCHECKBOX || type == BS_3STATE || type == BS_AUTO3STATE;
			const bool radio = type == BS_RADIOBUTTON || type == BS_AUTORADIOBUTTON;
			if (box || radio)
				b.push_back({ c, ::GetDlgCtrlID(c), radio, (st & WS_GROUP) != 0 });
		}
		int done = 0;
		for (size_t i = 0; i < b.size() && done < 40; i++)
		{
			if (!b[i].radio)
			{
				const LRESULT was = sendTo(b[i].h, BM_GETCHECK);
				for (int k = 0; k < 2; k++)
				{
					sendTo(b[i].h, BM_SETCHECK, (was == BST_CHECKED) == (k == 0) ? BST_UNCHECKED : BST_CHECKED);
					sendTo(page, WM_COMMAND, MAKEWPARAM(b[i].id, BN_CLICKED), reinterpret_cast<LPARAM>(b[i].h));
					idle(5);
				}
				++done;
				continue;
			}
			// a group of radio buttons: each in turn, then the one that was set
			size_t e = i + 1;
			while (e < b.size() && b[e].radio && !b[e].group)
				++e;
			size_t was = i;
			for (size_t k = i; k < e; k++)
				if (sendTo(b[k].h, BM_GETCHECK) == BST_CHECKED)
					was = k;
			auto choose = [&](size_t k) {
				for (size_t j = i; j < e; j++)
					sendTo(b[j].h, BM_SETCHECK, j == k ? BST_CHECKED : BST_UNCHECKED);
				sendTo(page, WM_COMMAND, MAKEWPARAM(b[k].id, BN_CLICKED), reinterpret_cast<LPARAM>(b[k].h));
				idle(5);
			};
			for (size_t k = i; k < e && k < i + 8; k++)
				if (k != was)
					choose(k);
			choose(was);
			done += static_cast<int>(e - i);
			i = e - 1;
		}
	}

	struct PageFind
	{
		HWND found;
	};

	BOOL CALLBACK visiblePage(HWND h, LPARAM lp)
	{
		if (::IsWindowVisible(h) && classIs(h, L"#32770"))
		{
			reinterpret_cast<PageFind*>(lp)->found = h;
			return FALSE;
		}
		return TRUE;
	}

	void darkPage(HWND page, bool allTones)
	{
		static const int modes[] = { IDC_RADIO_DARKMODE_LIGHTMODE, IDC_RADIO_DARKMODE_DARKMODE, IDC_RADIO_DARKMODE_FOLLOWWINDOWS };
		static const int toneIds[] = { IDC_RADIO_DARKMODE_BLACK, IDC_RADIO_DARKMODE_RED, IDC_RADIO_DARKMODE_GREEN,
			IDC_RADIO_DARKMODE_BLUE, IDC_RADIO_DARKMODE_PURPLE, IDC_RADIO_DARKMODE_CYAN, IDC_RADIO_DARKMODE_OLIVE,
			IDC_RADIO_DARKMODE_CUSTOMIZED, IDC_RADIO_DARKMODE_RT };
		auto radio = [&](int id) {   // one radio button of its group (mode or tone), as a click sets it
			HWND r = ::GetDlgItem(page, id);
			if (!r || !::IsWindowEnabled(r))
				return;
			const bool mode = std::find(std::begin(modes), std::end(modes), id) != std::end(modes);
			if (mode)
				for (int o : modes)
					sendTo(::GetDlgItem(page, o), BM_SETCHECK, o == id ? BST_CHECKED : BST_UNCHECKED);
			else
				for (int o : toneIds)
					sendTo(::GetDlgItem(page, o), BM_SETCHECK, o == id ? BST_CHECKED : BST_UNCHECKED);
			sendTo(page, WM_COMMAND, MAKEWPARAM(id, BN_CLICKED), reinterpret_cast<LPARAM>(r), 300000);
			idle(80);
		};
		const bool wasDark = sendTo(::GetDlgItem(page, IDC_RADIO_DARKMODE_DARKMODE), BM_GETCHECK) == BST_CHECKED;
		radio(wasDark ? IDC_RADIO_DARKMODE_LIGHTMODE : IDC_RADIO_DARKMODE_DARKMODE);
		radio(wasDark ? IDC_RADIO_DARKMODE_DARKMODE : IDC_RADIO_DARKMODE_LIGHTMODE);
		if (!wasDark && !allTones)
			return;
		if (!wasDark)
			radio(IDC_RADIO_DARKMODE_DARKMODE);
		if (allTones)
			for (int id : { IDC_RADIO_DARKMODE_BLACK, IDC_RADIO_DARKMODE_RED, IDC_RADIO_DARKMODE_GREEN, IDC_RADIO_DARKMODE_BLUE,
					IDC_RADIO_DARKMODE_PURPLE, IDC_RADIO_DARKMODE_CYAN, IDC_RADIO_DARKMODE_OLIVE, IDC_RADIO_DARKMODE_CUSTOMIZED })
				radio(id);
		const int tones = itemCount(page, IDC_COMBO_DARKMODE_RT);
		const int now = itemNow(page, IDC_COMBO_DARKMODE_RT);
		for (int i = 0; i < tones; i += (allTones ? 1 : 3))
			pick(page, IDC_COMBO_DARKMODE_RT, i);
		pick(page, IDC_COMBO_DARKMODE_RT, now < 0 ? 0 : now);
		if (!wasDark)
			radio(IDC_RADIO_DARKMODE_LIGHTMODE);
	}

	// Preferences: every page, every check box and radio button there toggled and put back; dark mode and tones;
	// the interface language switched and back
	void tourPreferences(bool toggles, bool tones, bool languages)
	{
		cmdPost(IDM_SETTING_PREFERENCE);
		HWND p = dlgWith(IDC_LIST_DLGTITLE);
		if (!p)
			return;
		auto shownPage = [p]() {
			PageFind pf{ nullptr };
			::EnumChildWindows(p, visiblePage, reinterpret_cast<LPARAM>(&pf));
			return pf.found;
		};
		const int pages = itemCount(p, IDC_LIST_DLGTITLE);
		for (int i = 0; i < pages; i++)
		{
			const std::wstring name = lower(itemText(p, IDC_LIST_DLGTITLE, i));
			pick(p, IDC_LIST_DLGTITLE, i);
			HWND page = shownPage();
			if (!page)
				continue;
			if (::GetDlgItem(page, IDC_RADIO_DARKMODE_DARKMODE))
			{
				darkPage(page, tones);
				continue;
			}
			// not these: file associations (the registry), cloud / default folder / multi-instance / search engine
			if (name.find(L"association") != std::wstring::npos || name.find(L"cloud") != std::wstring::npos ||
				name.find(L"directory") != std::wstring::npos || name.find(L"instance") != std::wstring::npos ||
				name.find(L"search engine") != std::wstring::npos)
				continue;
			if (toggles)
				togglePage(page);
		}
		// the interface language, last (a right-to-left one can rebuild the dialogs): another one, a right-to-left
		// one, then back
		pick(p, IDC_LIST_DLGTITLE, 0);
		HWND page = shownPage();
		if (languages && page && ::GetDlgItem(page, IDC_COMBO_LOCALIZATION))
		{
			const int n = itemCount(page, IDC_COMBO_LOCALIZATION);
			const int was = itemNow(page, IDC_COMBO_LOCALIZATION);
			int rtl = -1;
			for (int k = 0; k < n && rtl < 0; k++)
			{
				const std::wstring t = itemText(page, IDC_COMBO_LOCALIZATION, k);
				if (!t.empty() && t[0] >= 0x0590 && t[0] <= 0x06FF)
					rtl = k;   // Hebrew or Arabic script
			}
			for (int k : { n / 3, rtl, was })
				if (k >= 0 && k < n && ::IsWindow(page))
				{
					pick(page, IDC_COMBO_LOCALIZATION, k);
					idle(150);
				}
		}
		if (::IsWindow(p))
			closeDlg(p);
	}

	// Style Configurator: every language and some of its styles, then the themes one after another (Cancel restores)
	void tourStyles(bool all)
	{
		cmdPost(IDM_LANGSTYLE_CONFIG_DLG);
		HWND d = dlgWith(IDC_SWITCH2THEME_COMBO);
		if (!d)
			return;
		const int langs = itemCount(d, IDC_LANGUAGES_COMBO);
		for (int i = 0; i < langs; i += (all ? 1 : 4))
		{
			pick(d, IDC_LANGUAGES_COMBO, i);
			const int styles = itemCount(d, IDC_STYLES_LIST);
			for (int k = 0; k < styles && k < (all ? 4 : 2); k++)
				pick(d, IDC_STYLES_LIST, k);
		}
		pick(d, IDC_LANGUAGES_COMBO, 0);
		pick(d, IDC_STYLES_LIST, 0);
		for (int id : { IDC_BOLD_CHECK, IDC_ITALIC_CHECK, IDC_UNDERLINE_CHECK })
		{
			HWND b = ::GetDlgItem(d, id);
			if (!b || !::IsWindowEnabled(b))
				continue;
			const LRESULT was = sendTo(b, BM_GETCHECK);
			setCheck(d, id, was != BST_CHECKED);
			setCheck(d, id, was == BST_CHECKED);
		}
		const int themes = itemCount(d, IDC_SWITCH2THEME_COMBO);
		const int was = itemNow(d, IDC_SWITCH2THEME_COMBO);
		for (int i = 0; i < themes && i < (all ? 40 : 6); i++)
		{
			pick(d, IDC_SWITCH2THEME_COMBO, i);
			idle(60);
		}
		if (was >= 0)
			pick(d, IDC_SWITCH2THEME_COMBO, was);
		closeDlg(d);
	}

	void tourTabsDialog(int menuId, int anchorId, const wchar_t* search, int searchId)
	{
		cmdPost(menuId);
		HWND d = dlgWith(anchorId, 20000);
		if (!d)
			return;
		HWND tab = childOfClass(d, L"SysTabControl32");
		const int n = tab ? static_cast<int>(sendTo(tab, TCM_GETITEMCOUNT)) : 0;
		for (int i = 0; i < n; i++)
			pickTab(d, tab, i);
		if (n)
			pickTab(d, tab, 0);
		if (search && searchId)
		{
			for (const wchar_t* t : { L"c", search, L"" })
				setText(d, searchId, t);
		}
		closeDlg(d);
		if (::IsWindowVisible(d))
		{
			click(d, IDOK);
			closeDlg(d);
		}
	}

	// the other dialogs: Shortcut Mapper, Plugins Admin, User Defined Language, column editor, hashes, About
	void tourDialogs(bool all)
	{
		tourTabsDialog(IDM_SETTING_SHORTCUT_MAPPER, IDC_BABYGRID_TABBAR, L"find", IDC_BABYGRID_FILTER);
		tourTabsDialog(IDM_SETTING_PLUGINADM, IDC_PLUGINADM_SEARCH_EDIT, L"json", IDC_PLUGINADM_SEARCH_EDIT);
		if (!all)
			return;
		// User Defined Language (a panel with tabs)
		cmd(IDM_LANG_USER_DLG, 200);
		if (HWND u = dlgWith(kUdlRename, 3000))
		{
			HWND tab = childOfClass(u, L"SysTabControl32");
			const int n = tab ? static_cast<int>(sendTo(tab, TCM_GETITEMCOUNT)) : 0;
			for (int i = 0; i < n; i++)
				pickTab(u, tab, i);
			if (n)
				pickTab(u, tab, 0);
		}
		cmd(IDM_LANG_USER_DLG, 100);
		// the column editor on a small document
		HWND s = newDoc(IDM_LANG_TEXT);
		typeText(s, "one\ntwo\nthree\nfour\nfive\nsix\n", 0);
		sc(s, SCI_DOCUMENTSTART);
		cmdPost(IDM_EDIT_COLUMNMODE);
		if (HWND c = dlgWith(IDC_COL_TEXT_EDIT, 5000))
		{
			setCheck(c, IDC_COL_TEXT_RADIO, true);
			setCheck(c, IDC_COL_NUM_RADIO, false);
			setText(c, IDC_COL_TEXT_EDIT, L"| ");
			click(c, IDOK);
			if (!::IsWindowVisible(c))
				cmdPost(IDM_EDIT_COLUMNMODE);
			if ((c = dlgWith(IDC_COL_TEXT_EDIT, 5000)) != nullptr)
			{
				setCheck(c, IDC_COL_TEXT_RADIO, false);
				setCheck(c, IDC_COL_NUM_RADIO, true);
				setText(c, IDC_COL_INITNUM_EDIT, L"7");
				setText(c, IDC_COL_INCREASENUM_EDIT, L"3");
				setCheck(c, IDC_COL_HEX_RADIO, true);
				click(c, IDOK);
				closeDlg(c);
			}
		}
		// hashes of typed text
		for (int id : { IDM_TOOL_MD5_GENERATE, IDM_TOOL_SHA1_GENERATE, IDM_TOOL_SHA256_GENERATE, IDM_TOOL_SHA512_GENERATE })
		{
			cmdPost(id);
			if (HWND h = dlgWith(IDC_HASH_TEXT_EDIT, 5000))
			{
				setText(h, IDC_HASH_TEXT_EDIT, L"Notepad++ RT\r\nsecond line");
				setCheck(h, IDC_HASH_EACHLINE_CHECK, true);
				setCheck(h, IDC_HASH_EACHLINE_CHECK, false);
				closeDlg(h);
			}
		}
		dropDoc();
		// About, debug info, command line help
		for (int id : { IDM_ABOUT, IDM_DEBUGINFO, IDM_CMDLINEARGUMENTS })
		{
			cmdPost(id);
			::Sleep(800);
			idle();
			sweep();
		}
	}

	bool menuOpen()
	{
		struct M { bool open; } m{ false };
		::EnumWindows([](HWND h, LPARAM lp) -> BOOL {
			if (::IsWindowVisible(h) && classIs(h, L"#32768") && ofNpp(h))
			{
				reinterpret_cast<M*>(lp)->open = true;
				return FALSE;
			}
			return TRUE;
		}, reinterpret_cast<LPARAM>(&m));
		return m.open;
	}

	void key(UINT vk, DWORD ms)
	{
		::PostMessageW(N.main, WM_KEYDOWN, vk, 1);
		::Sleep(ms);
	}

	// the menu bar: every menu opened and walked down a few items (the RT dark menus, the scroll arrows of long ones);
	// the editor's and the tab bar's context menus
	void tourMenus()
	{
		::PostMessageW(N.main, WM_SYSCOMMAND, SC_KEYMENU, 'f');
		for (int t = 0; t < 30 && !menuOpen(); t++)
			::Sleep(50);
		if (menuOpen())
		{
			for (int m = 0; m < 13; m++)
			{
				for (int k = 0; k < 7; k++)
					key(VK_DOWN, 40);
				key(VK_RIGHT, 200);   // opens a submenu where there is one: the next VK_RIGHT goes on to the next menu
				key(VK_LEFT, 120);
				key(VK_RIGHT, 200);
			}
			::PostMessageW(N.main, WM_CANCELMODE, 0, 0);
			for (int t = 0; t < 40 && menuOpen(); t++)
				::Sleep(50);
		}
		idle();
		HWND s = sciNow();
		if (s)
		{
			RECT r = {};
			::GetWindowRect(s, &r);
			::PostMessageW(s, WM_CONTEXTMENU, reinterpret_cast<WPARAM>(s), MAKELPARAM((r.left + r.right) / 2, (r.top + r.bottom) / 2));
			for (int t = 0; t < 30 && !menuOpen(); t++)
				::Sleep(50);
			for (int k = 0; k < 8; k++)
				key(VK_DOWN, 40);
			::PostMessageW(N.main, WM_CANCELMODE, 0, 0);
			for (int t = 0; t < 40 && menuOpen(); t++)
				::Sleep(50);
			if (menuOpen())
				key(VK_ESCAPE, 200);
		}
		idle();
	}

	// the plugins' own commands (the Plugins menu): what they show and do on a copy of a sample, without the ones
	// that could reach beyond the trainer's copy (network, programs, files, registry, scripts)
	struct PluginCmd
	{
		std::wstring plugin, text;
		UINT id;
	};

	std::wstring menuText(HMENU m, UINT pos)
	{
		wchar_t b[256] = {};
		::GetMenuStringW(m, pos, b, 256, MF_BYPOSITION);
		std::wstring t;
		for (const wchar_t* p = b; *p; ++p)
			if (*p != L'&')
				t += (*p == L'\t') ? L' ' : *p;
		return t;
	}

	bool sounds(const std::wstring& text, std::initializer_list<const wchar_t*> words)
	{
		const std::wstring t = lower(text);
		for (const wchar_t* w : words)
			if (t.find(w) != std::wstring::npos)
				return true;
		return false;
	}

	std::vector<PluginCmd> pluginCommands()
	{
		std::vector<PluginCmd> v;
		HMENU bar = ::GetMenu(N.main);
		HMENU plugins = nullptr;
		for (int i = 0, n = ::GetMenuItemCount(bar); i < n && !plugins; i++)
			if (lower(menuText(bar, i)) == L"plugins")
				plugins = ::GetSubMenu(bar, i);
		if (!plugins)
			return v;
		for (int i = 0, n = ::GetMenuItemCount(plugins); i < n; i++)
		{
			HMENU sub = ::GetSubMenu(plugins, i);
			if (!sub)
				continue;   // Plugins Admin, Open Plugins Folder
			const std::wstring name = menuText(plugins, i);
			// plugins that run programs or scripts, talk to servers, register things or raise rights: none of theirs
			if (sounds(name, { L"exec", L"python", L"lua", L"jn ", L"jn-", L"javascript", L"ftp", L"s3", L"openai", L"gpt",
					L"activex", L"admin", L"git", L"svn", L"tortoise", L"translat", L"webedit", L"shell", L"cmd", L"console",
					L"terminal", L"run", L"compile", L"build", L"debug", L"http", L"web", L"mail", L"cloud", L"sync", L"backup",
					L"llm", L"assistant", L"chat", L"copilot", L"gemini", L"ollama", L"claude", L"share" }))
				continue;
			int taken = 0;
			std::vector<std::pair<HMENU, int>> items;
			for (int k = 0, m = ::GetMenuItemCount(sub); k < m; k++)
			{
				if (HMENU deeper = ::GetSubMenu(sub, k))
					for (int d = 0, dm = ::GetMenuItemCount(deeper); d < dm && d < 12; d++)
						items.push_back({ deeper, d });
				else
					items.push_back({ sub, k });
			}
			for (const auto& it : items)
			{
				const UINT id = ::GetMenuItemID(it.first, it.second);
				if (id == 0 || id == static_cast<UINT>(-1) || taken >= 8)
					continue;
				const std::wstring text = menuText(it.first, it.second);
				if (text.empty() || sounds(text, { L"http", L"www", L"web", L"site", L"online", L"donat", L"help", L"manual",
						L"document", L"wiki", L"forum", L"github", L"update", L"download", L"upload", L"install", L"connect",
						L"ftp", L"server", L"send", L"mail", L"print", L"delete", L"remove", L"erase", L"kill", L"terminat",
						L"shutdown", L"restart", L"exit", L"quit", L"run", L"exec", L"launch", L"start", L"shell", L"cmd",
						L"console", L"terminal", L"powershell", L"compile", L"build", L"debug", L"regist", L"associat",
						L"explorer", L"folder", L"directory", L"save", L"rename", L"move", L"backup", L"restore", L"import",
						L"export", L"sync", L"git", L"svn", L"commit", L"push", L"pull", L"translat", L"google", L"bing",
						L"openai", L"chatgpt", L"admin", L"elevat", L"reload", L"revert", L"discard", L"clear", L"reset",
						L"script", L"macro", L"record", L"browser", L"open", L"load", L"session", L"project", L"workspace",
						L"submit", L"report", L"licen", L"close", L"file", L"disk", L"drive", L"network", L"proxy" }))
					continue;
				v.push_back({ name, text, id });
				++taken;
			}
		}
		return v;
	}

	std::vector<PluginCmd> g_pluginCmds;   // round-robin over the plugins; found once, the ids stay over restarts
	size_t g_pluginNext = 0;               // the next one to run (after a restart: after the one that ended Notepad++)
	ULONGLONG g_pluginStop = 0;

	void findPluginCommands()
	{
		const std::vector<PluginCmd> all = pluginCommands();
		std::vector<std::vector<PluginCmd>> per;
		for (const auto& c : all)
		{
			if (per.empty() || per.back()[0].plugin != c.plugin)
				per.push_back({});
			per.back().push_back(c);
		}
		g_pluginCmds.clear();
		for (size_t k = 0; k < 8; k++)
			for (const auto& p : per)
				if (k < p.size())
					g_pluginCmds.push_back(p[k]);
		g_pluginNext = 0;
		g_pluginStop = ::GetTickCount64() + (g_roundEnd - ::GetTickCount64()) * 6 / 10;
		say("   %d plugin commands of %d plugins to try", static_cast<int>(g_pluginCmds.size()), static_cast<int>(per.size()));
	}

	void tourPluginCommands()
	{
		const std::wstring work = g_files + L"\\gen\\lang.cpp", other = g_files + L"\\gen\\lang2.cpp";
		if (askDump())
			note("   early profile write before the plugin commands");
		openFile(other);
		openFile(work);
		int n = 0;
		for (; g_pluginNext < g_pluginCmds.size(); ++g_pluginNext)
		{
			const PluginCmd& c = g_pluginCmds[g_pluginNext];
			if (!timeLeft() || ::GetTickCount64() >= g_pluginStop)
			{
				say("   the plugin commands' share of the round is used up after %d of them", static_cast<int>(g_pluginNext));
				break;
			}
			if (n && n % 25 == 0)
			{
				// a fresh copy of the file: the old one closes as it is (marked saved, not saved)
				HWND s = sciNow();
				sc(s, SCI_SETSAVEPOINT);
				cmd(IDM_FILE_CLOSEALL);
				openFile(other);
				openFile(work);
			}
			if (n && n % 100 == 0 && askDump())
				note("   early profile write");
			note("   plugin command %d: %s: %s", static_cast<int>(g_pluginNext), u8(c.plugin).c_str(), u8(c.text).c_str());
			HWND s = sciNow();
			sc(s, SCI_GOTOLINE, 10);
			for (int i = 0; i < 12; i++)
				sc(s, SCI_LINEDOWNEXTEND);   // a selection for the commands that work on one
			::PostMessageW(N.main, WM_COMMAND, c.id, 0);
			::Sleep(300);
			idle(20);
			keepNone();
			sweep();
			++n;
		}
		say("   %d plugin commands run", n);
		HWND s = sciNow();
		sc(s, SCI_SETSAVEPOINT);
		cmd(IDM_FILE_CLOSEALL);
	}

	// ------------------------------------------------------------------------------------- round settings ---

	std::string xmlEsc(const std::string& s)
	{
		std::string o;
		for (char c : s)
		{
			switch (c)
			{
				case '&': o += "&amp;"; break;
				case '<': o += "&lt;"; break;
				case '>': o += "&gt;"; break;
				case '"': o += "&quot;"; break;
				default: o += c;
			}
		}
		return o;
	}

	struct MacroText
	{
		std::string x;

		void act(int type, int msg, long long w, long long l, const std::string& s = "")
		{
			x += "            <Action type=\"" + std::to_string(type) + "\" message=\"" + std::to_string(msg) +
				"\" wParam=\"" + std::to_string(w) + "\" lParam=\"" + std::to_string(l) + "\" sParam=\"" + xmlEsc(s) + "\" />\n";
		}
		void menu(int id) { act(2, 0, id, 0); }
		void sci(int msg, long long w = 0, long long l = 0) { act(0, msg, w, l); }
		void sciText(int msg, const std::string& s) { act(1, msg, 0, 0, s); }
		// one search as the Find dialog records it (FindReplaceDlg::execSavedCommand)
		void find(const std::string& what, int type, int flags, int exec, const std::string& repl = "", const std::string& dir = "",
			const std::string& filters = "")
		{
			act(3, IDC_FRCOMMAND_INIT, 0, 0);
			act(3, IDFINDWHAT, 0, 0, what);
			act(3, IDNORMAL, 0, type);
			act(3, IDREPLACEWITH, 0, 0, repl);
			if (!dir.empty())
			{
				act(3, IDD_FINDINFILES_DIR_COMBO, 0, 0, dir);
				act(3, IDD_FINDINFILES_FILTERS_COMBO, 0, 0, filters);
			}
			act(3, IDC_FRCOMMAND_BOOLEANS, 0, flags);
			act(3, IDC_FRCOMMAND_EXEC, 0, exec);
		}
	};

	std::string macro(const char* name, const MacroText& m)
	{
		return std::string("        <Macro name=\"") + name + "\" Ctrl=\"no\" Alt=\"no\" Shift=\"no\" Key=\"0\">\n" + m.x + "        </Macro>\n";
	}

	int g_macros = 0;

	// shortcuts.xml of a round: its macros are the search tour (run as menu commands ID_MACRO + n)
	std::string shortcutsXml()
	{
		const int W = IDF_WRAP | IDF_WHICH_DIRECTION, MC = IDF_MATCHCASE, WW = IDF_WHOLEWORD, DOT = IDF_REDOTMATCHNL;
		const std::string files = u8(g_files);
		MacroText a;   // normal and extended, on the big log
		a.sci(SCI_DOCUMENTSTART);
		a.find("ERROR", 0, W, IDCCOUNTALL);
		a.find("ERROR", 0, W | MC, IDCCOUNTALL);
		a.find("timeout", 0, W | WW, IDCCOUNTALL);
		for (int i = 0; i < 8; i++)
			a.find("WARN", 0, W, IDOK);
		a.find("module", 0, W, IDC_FINDPREV);
		a.find("\\t", 1, W, IDCCOUNTALL);
		a.find("\\r\\n", 1, W, IDCCOUNTALL);
		a.find("\\x41\\x42", 1, W, IDCCOUNTALL);
		a.find("session", 0, W | IDF_MARKLINE_CHECK | IDF_PURGE_CHECK, IDCMARKALL);
		a.menu(IDM_SEARCH_NEXT_BOOKMARK);
		if (g_clipboard)
			a.menu(IDM_SEARCH_COPYMARKEDLINES);
		a.find("", 0, W, IDC_CLEAR_ALL);
		a.menu(IDM_SEARCH_CLEAR_BOOKMARKS);
		a.find("disk full", 0, W, IDC_FINDALL_CURRENTFILE);
		MacroText b;   // regular expressions, on the big log
		b.sci(SCI_DOCUMENTSTART);
		for (const char* re : { "^\\d{4}-\\d{2}-\\d{2} \\d{2}:\\d{2}:\\d{2}\\.\\d{3} \\[ERROR\\]", "\\b(\\w+)\\s+\\1\\b",
				"(?i)\\b(?:fail(?:ed|ure)?|denied)\\b", "id=[0-9a-f]{8}", "(?<=user=)\\w+", "\\d+(?= ms)", "[A-Z]{4,}",
				"^.{120,}$", "^(?!.*INFO).*$", "\\x{263A}|\\x{2603}", "[[:alpha:]]+\\d+", "(a|b|c)+d" })
		{
			b.find(re, 2, W, IDCCOUNTALL);
			b.find(re, 2, W, IDOK);
		}
		b.find("^(.*)(\\r?\\n\\1)+$", 2, W, IDCMARKALL);
		b.find("", 2, W, IDC_CLEAR_ALL);
		b.find("start.*?end", 2, W | DOT, IDCCOUNTALL);
		b.find("job (\\d+) took (\\d+) ms", 2, W, IDC_FINDALL_CURRENTFILE);
		MacroText c;   // replace, on Notepad_plus.cpp: each undone
		c.sci(SCI_DOCUMENTSTART);
		c.find("nullptr", 0, W | MC | WW, IDREPLACEALL, "NULL");
		c.menu(IDM_EDIT_UNDO);
		c.find("(\\w+)\\s*==\\s*(\\w+)", 2, W, IDREPLACEALL, "\\2 == \\1");
		c.menu(IDM_EDIT_UNDO);
		c.find("^\\s+", 2, W, IDREPLACEALL, "");
		c.menu(IDM_EDIT_UNDO);
		c.find("\\b([a-z])(\\w*)", 2, W | MC, IDREPLACEALL, "\\u\\1\\2");
		c.menu(IDM_EDIT_UNDO);
		c.find("(?<name>_\\w+)", 2, W, IDREPLACEALL, "$+{name}");
		c.menu(IDM_EDIT_UNDO);
		c.find("\\t", 1, W, IDREPLACEALL, "    ");
		c.menu(IDM_EDIT_UNDO);
		for (int i = 0; i < 5; i++)
			c.find("return", 0, W, IDREPLACE, "return ");
		c.menu(IDM_EDIT_UNDO);
		c.find("if", 0, W | WW, IDC_FINDALL_OPENEDFILES);
		c.find("void", 0, W | WW, IDC_REPLACE_OPENEDFILES, "void");
		c.menu(IDM_EDIT_UNDO);
		MacroText d;   // find in files, in the work folder
		d.find("include", 0, W | IDF_FINDINFILES_RECURSIVE_CHECK, IDD_FINDINFILES_FIND_BUTTON, "", files, "*.*");
		d.find("fun\\w+\\(", 2, W | IDF_FINDINFILES_RECURSIVE_CHECK, IDD_FINDINFILES_FIND_BUTTON, "", files, "*.c *.cpp *.js *.py");
		MacroText e;   // typing through the macro engine (SCI_REPLACESEL + SCN_CHARADDED: completion and auto-insert)
		e.menu(IDM_FILE_NEW);
		e.menu(IDM_LANG_CPP);
		for (const char* t : { "int", " ", "main", "(", ")", "\n", "{", "\n", "return", " ", "0", ";", "\n", "}", "\n" })
		{
			if (t[0] == '\n')
				e.sci(SCI_NEWLINE);
			else
				e.sciText(SCI_REPLACESEL, t);
		}
		e.sci(SCI_SELECTALL);
		e.menu(IDM_EDIT_BLOCK_COMMENT);   // the trainer closes this new document without the "save?" question
		std::string x = "<?xml version=\"1.0\" encoding=\"UTF-8\" ?>\n<NotepadPlus>\n    <InternalCommands />\n    <Macros>\n";
		x += macro("pgo search", a) + macro("pgo regex", b) + macro("pgo replace", c) + macro("pgo files", d) + macro("pgo typing", e);
		x += "    </Macros>\n    <UserDefinedCommands />\n    <PluginCommands />\n    <ScintillaKeys />\n</NotepadPlus>\n";
		g_macros = 4;   // the first four: the fifth (typing) is played by its own step
		return x;
	}

	std::string configXml(bool dark, int tone)
	{
		static const char* rtThemes[] = { "RT Purple.xml", "RT Blue.xml", "RT Teal.xml", "RT Green.xml", "RT Orange.xml",
			"RT Red.xml", "RT Pink.xml", "RT Gray.xml" };
		const char* theme = (tone >= 8 && tone < 16) ? rtThemes[tone - 8] : "DarkModeDefault.xml";
		char b[3000];
		snprintf(b, sizeof b,
			"<?xml version=\"1.0\" encoding=\"UTF-8\" ?>\n"
			"<NotepadPlus>\n"
			"    <GUIConfigs>\n"
			"        <GUIConfig name=\"DarkMode\" enable=\"%s\" colorTone=\"%d\" darkThemeName=\"%s\" lightThemeName=\"\" />\n"
			"        <GUIConfig name=\"noUpdate\" intervalDays=\"15\" nextUpdateDate=\"20991231\" autoUpdateMode=\"1\">yes</GUIConfig>\n"
			"        <GUIConfig name=\"auto-insert\" parentheses=\"yes\" brackets=\"yes\" curlyBrackets=\"yes\" quotes=\"yes\" doubleQuotes=\"yes\" htmlXmlTag=\"yes\" />\n"
			"        <GUIConfig name=\"auto-completion\" autoCAction=\"3\" triggerFromNbChar=\"1\" autoCIgnoreNumbers=\"yes\" insertSelectedItemUseENTER=\"yes\" insertSelectedItemUseTAB=\"yes\" autoCBrief=\"no\" funcParams=\"yes\" />\n"
			"    </GUIConfigs>\n"
			"</NotepadPlus>\n", dark ? "yes" : "no", tone, theme);
		return b;
	}

	// ------------------------------------------------------------------------------------- generated files ---

	void makeGenerated()
	{
		const std::wstring gen = g_work + L"\\gen";
		makeDirs(gen);
		const char* lv[] = { "INFO ", "INFO ", "INFO ", "DEBUG", "WARN ", "ERROR", "INFO ", "TRACE" };
		const char* mods[] = { "net.http", "db.pool", "ui.main", "io.disk", "auth.session", "cache", "scheduler", "parser" };
		const char* msgs[] = { "request done", "connection opened", "timeout waiting for reply", "user=alice logged in",
			"retrying after failure", "disk full on volume", "job %u took %u ms", "cache miss for key", "start of batch ... end",
			"access denied", "value value repeated", "session expired" };
		std::string log;
		log.reserve(6 << 20);
		unsigned seed = 12345;
		auto rnd = [&seed]() { seed = seed * 1103515245u + 12345u; return (seed >> 8) & 0xFFFF; };
		const int lines = g_quick ? 8000 : 60000;
		for (int i = 0; i < lines; i++)
		{
			char m[160];
			snprintf(m, sizeof m, msgs[rnd() % 12], rnd() % 900, rnd() % 5000);
			char line[300];
			snprintf(line, sizeof line, "2026-11-%02d %02d:%02d:%02d.%03d [%s] %s: %s id=%08x\r\n", 1 + i / 2200 % 28, i / 3600 % 24,
				i / 60 % 60, i % 60, rnd() % 1000, lv[rnd() % 8], mods[rnd() % 8], m, rnd() * 65536u + rnd());
			log += line;
		}
		writeBytes(gen + L"\\big.log", log);

		std::string lines2;
		const char* words[] = { "apple", "Banana", "cherry", "date", "Elder", "fig", "grape", "  indented", "\ttabbed", "x" };
		for (int i = 0; i < 3000; i++)
		{
			char l[200];
			const unsigned r = rnd();
			if (i % 17 == 0)
				snprintf(l, sizeof l, "\r\n");
			else if (i % 23 == 0)
				snprintf(l, sizeof l, "%s %s   \r\n", words[r % 10], words[(r >> 4) % 10]);
			else
				snprintf(l, sizeof l, "%s %d,%02d %s %u.%u see http://example.com/%u\r\n", words[r % 10], r % 1000, r % 100,
					words[(r >> 3) % 10], r % 77, r % 9, r % 50);
			lines2 += l;
			if (i % 31 == 0)
				lines2 += l;   // duplicate lines
		}
		writeBytes(gen + L"\\lines.txt", lines2);

		std::string json = "[\n";
		for (int i = 0; i < (g_quick ? 800 : 6000); i++)
		{
			char o[300];
			snprintf(o, sizeof o, "  {\"id\": %d, \"name\": \"item %d\", \"tags\": [\"a\", \"b%d\"], \"price\": %d.%02d, \"ok\": %s, "
				"\"nested\": {\"x\": %d, \"y\": null}}%s\n", i, i, i % 7, i % 500, i % 100, i % 3 ? "true" : "false", i * 3,
				i + 1 < (g_quick ? 800 : 6000) ? "," : "");
			json += o;
		}
		json += "]\n";
		writeBytes(gen + L"\\big.json", json);

		std::string longl;
		for (int i = 0; i < 300; i++)
		{
			for (int k = 0; k < 600; k++)
				longl += words[(i + k) % 10];
			longl += "\r\n";
		}
		writeBytes(gen + L"\\longlines.txt", longl);

		// one big C++ file out of the C/C++ samples and Notepad++'s own sources
		std::vector<std::wstring> src;
		listFiles(g_samples, src);
		std::string cpp;
		for (int round = 0; round < 3 && cpp.size() < 400000; round++)
			for (const auto& f : src)
				if (endsWith(f, L".cpp") || endsWith(f, L".cxx") || endsWith(f, L".c") || endsWith(f, L".h"))
				{
					cpp += readBytes(f);
					if (cpp.size() >= 400000)
						break;
				}
		writeBytes(gen + L"\\big.cpp", cpp);
		size_t cut = cpp.size() < 24000 ? cpp.size() : cpp.find('\n', 24000);
		const std::string lang = cpp.substr(0, cut == std::string::npos ? cpp.size() : cut + 1);
		writeBytes(gen + L"\\lang.cpp", lang);   // the language loop and the plugin commands
		std::string lang2;   // a changed copy for the plugins that compare two files
		int ln = 0;
		for (size_t p = 0; p < lang.size();)
		{
			size_t e = lang.find('\n', p);
			e = (e == std::string::npos) ? lang.size() : e + 1;
			std::string l = lang.substr(p, e - p);
			if (++ln % 9 == 0)
				l = "// changed\r\n" + l;
			else if (ln % 13 == 0)
				l.clear();
			lang2 += l;
			p = e;
		}
		writeBytes(gen + L"\\lang2.cpp", lang2);
	}

	// ------------------------------------------------------------------------------------------ the rounds ---

	struct Round
	{
		const char* name;
		bool dark;
		int tone;
		bool plugins;
		int minutes;
	};

	BOOL CALLBACK findMain(HWND h, LPARAM lp)
	{
		if (ofNpp(h) && classIs(h, kMainClass))
		{
			*reinterpret_cast<HWND*>(lp) = h;
			return FALSE;
		}
		return TRUE;
	}

	bool startNpp(const std::wstring& settings, bool plugins, const std::vector<std::wstring>& files)
	{
		std::wstring cl = L"\"" + g_nppExe + L"\" -multiInst -nosession -settingsDir=\"" + settings + L"\"";
		if (!plugins)
			cl += L" -noPlugin";
		for (const auto& f : files)
			cl += L" \"" + f + L"\"";
		std::vector<wchar_t> buf(cl.begin(), cl.end());
		buf.push_back(0);
		STARTUPINFOW si = {};
		si.cb = sizeof si;
		si.dwFlags = STARTF_USESHOWWINDOW;
		si.wShowWindow = SW_SHOWMAXIMIZED;
		PROCESS_INFORMATION pi = {};
		if (!::CreateProcessW(g_nppExe.c_str(), buf.data(), nullptr, nullptr, FALSE, 0, nullptr, g_nppDir.c_str(), &si, &pi))
		{
			say("cannot start %s (error %lu)", u8(g_nppExe).c_str(), ::GetLastError());
			return false;
		}
		::CloseHandle(pi.hThread);
		N = Proc{};
		N.h = pi.hProcess;
		N.pid = pi.dwProcessId;
		g_noAnswer = 0;
		const ULONGLONG t = ::GetTickCount64();
		while (::GetTickCount64() - t < 240000)
		{
			if (::WaitForSingleObject(N.h, 150) != WAIT_TIMEOUT)
			{
				DWORD code = 0;
				::GetExitCodeProcess(N.h, &code);
				say("Notepad++ ended while starting (exit code 0x%lX)", code);
				return false;
			}
			HWND w = nullptr;
			::EnumWindows(findMain, reinterpret_cast<LPARAM>(&w));
			if (w && ::IsWindowVisible(w))
			{
				N.main = w;
				break;
			}
		}
		if (!N.main)
		{
			say("no Notepad++ window after 4 minutes");
			return false;
		}
		// the start goes on after the window shows (plugins, NPPN_READY): wait until it answers at once
		for (int ok = 0; ok < 3 && ::GetTickCount64() - t < 300000;)
		{
			DWORD_PTR r = 0;
			if (::SendMessageTimeoutW(N.main, WM_NULL, 0, 0, SMTO_NORMAL, 1000, &r))
				++ok;
			::Sleep(400);
			if (!alive())
				return false;
		}
		say("Notepad++ is up after %.1f s", (::GetTickCount64() - t) / 1000.0);
		return true;
	}

	// the early write of the profiles so far (notepad++.exe and every instrumented plugin; winmain.cpp's PGO thread):
	// what a crash later in the round would take with it is kept
	bool askDump(DWORD ms)
	{
		wchar_t name[64];
		swprintf(name, 64, L"Local\\NppRtPgoDump-%lu", N.pid);
		HANDLE ask = ::OpenEventW(EVENT_MODIFY_STATE, FALSE, name);
		swprintf(name, 64, L"Local\\NppRtPgoDumped-%lu", N.pid);
		HANDLE done = ::OpenEventW(SYNCHRONIZE, FALSE, name);
		bool ok = false;
		if (ask && done)
		{
			::SetEvent(ask);
			ok = ::WaitForSingleObject(done, ms) == WAIT_OBJECT_0;
		}
		if (ask)
			::CloseHandle(ask);
		if (done)
			::CloseHandle(done);
		return ok;
	}

	void endNpp()
	{
		if (N.h && alive())
		{
			try
			{
				cmd(IDM_FILE_CLOSEALL, 50);
			}
			catch (RoundOver&)
			{
			}
		}
		if (N.h && alive())
		{
			::PostMessageW(N.main, WM_CLOSE, 0, 0);
			if (::WaitForSingleObject(N.h, 150000) == WAIT_TIMEOUT)
			{
				say("Notepad++ does not close: asking it to write its profile, then ending it");
				if (askDump(60000))
					say("   profile written");
				::TerminateProcess(N.h, 0xDEAD);
				::WaitForSingleObject(N.h, 10000);
			}
		}
		if (N.h)
		{
			DWORD code = 0;
			::GetExitCodeProcess(N.h, &code);
			FILETIME c = {}, e = {}, k = {}, u = {};
			double user = 0, kernel = 0;
			if (::GetProcessTimes(N.h, &c, &e, &k, &u))
			{
				kernel = (static_cast<ULONGLONG>(k.dwHighDateTime) << 32 | k.dwLowDateTime) / 1e7;
				user = (static_cast<ULONGLONG>(u.dwHighDateTime) << 32 | u.dwLowDateTime) / 1e7;
			}
			say("Notepad++ closed (exit code 0x%lX), %.1f s of CPU (user %.1f, kernel %.1f)", code, user + kernel, user,
				kernel);
			::CloseHandle(N.h);
		}
		N = Proc{};
	}

	void runRound(const Round& r, int minutes)
	{
		say("=== round \"%s\": %s%s, %s ===", r.name, r.dark ? "dark" : "light", r.dark ? (r.tone >= 8 ? " RT colour" : " colour") : "",
			r.plugins ? "with the plugins" : "no plugins");
		const std::wstring settings = g_work + L"\\settings-" + std::wstring(r.name, r.name + strlen(r.name));
		makeDirs(settings);
		writeBytes(settings + L"\\config.xml", configXml(r.dark, r.tone));
		writeBytes(settings + L"\\shortcuts.xml", shortcutsXml());
		for (const wchar_t* old : { L"session.xml", L"langs.xml", L"stylers.xml", L"contextMenu.xml", L"nativeLang.xml" })
			::DeleteFileW((settings + L"\\" + old).c_str());   // the trainer's own copies, from an earlier run
		const int copied = copyTree(g_samples, g_files);
		copyTree(g_work + L"\\gen", g_files + L"\\gen");
		say("%d sample files ready", copied);
		const std::wstring name(r.name, r.name + strlen(r.name));
		const bool start = name == L"start";
		std::vector<std::wstring> first = { g_files + L"\\misc\\Notepad_plus.cpp", g_files + L"\\gen\\lines.txt" };
		if (!startNpp(settings, r.plugins, first))
		{
			endNpp();
			return;
		}
		g_roundEnd = ::GetTickCount64() + 60000ull * static_cast<unsigned>(minutes > 0 ? minutes : r.minutes);
		g_timeUp = false;
		const int boxes0 = g_boxes;
		try
		{
			::ShowWindow(N.main, SW_MAXIMIZE);
			idle(200);
			const bool dark = name == L"dark", light = name == L"light", tones = name == L"tones", plug = name == L"plugins";
			if (!start)
			{
				// the round's shortcuts.xml macros run only once it is validated (Run > Validate shortcuts.xml)
				// the tour is split between the rounds: dark has the editing, light the files (every part paints in
				// both looks anyway), tones the colours, plugins what plugins hook into; the samples fill each
				// round's remaining time (dark and light take every second one, from different starts)
				step("function list panel", [] { cmd(IDM_EXECUTE_VALIDATE_SHORTCUTSXML); cmd(IDM_VIEW_FUNC_LIST, 100); });
				if (dark || light)
					step("typing", [&] { tourTyping(dark); });
				if (dark)
					step("edit commands", [] { tourEdit(true); });
				if (dark)
					step("search and replace", [] { tourSearch(g_macros); });
				if (dark)
					step("macro typing", [] { cmd(kIdMacro + 4, 50); dropDoc(); });
				if (plug)
				{
					step("find the plugin commands", [] { findPluginCommands(); });
					for (int restarts = 0;; restarts++)
					{
						try
						{
							step("plugin commands", [] { tourPluginCommands(); });
							break;
						}
						catch (RoundOver&)
						{
							if (g_pluginNext >= g_pluginCmds.size() || restarts >= 6 || !timeLeft())
								throw;
							const PluginCmd& c = g_pluginCmds[g_pluginNext];
							say("   Notepad++ ended at the plugin command \"%s: %s\": starting it again, on after that one",
								u8(c.plugin).c_str(), u8(c.text).c_str());
							endNpp();
							++g_pluginNext;
							if (!startNpp(settings, r.plugins, first))
								throw;
							::ShowWindow(N.main, SW_MAXIMIZE);
							idle(200);
							cmd(IDM_EXECUTE_VALIDATE_SHORTCUTSXML);
						}
					}
				}
				if (dark || plug)
					step("views and panels", [&] { tourViews(dark); });
				if (dark)
					step("macros", [] { tourMacros(); });
				step("preferences", [&] { tourPreferences(dark, dark || tones, dark); });
				if (dark || light)
					step("style configurator", [&] { tourStyles(dark); });
				step("dialogs", [&] { tourDialogs(dark || light); });
				step("menus", [] { tourMenus(); });
				if (light)
					step("encodings", [] { tourEncodings(!g_quick); });
				if (light)
					step("big files", [] { tourBig(); });
				if (light || plug)
					step("languages", [&] { tourLanguages(light); });
				if (light)
					step("edit commands (some)", [] { tourEdit(false); });
				step("samples", [&] { tourSamples(g_quick ? 12 : ((dark || light) ? 2 : 5), light ? 1 : (plug ? 2 : 0)); });
			}
			else
				step("start and close", [] { idle(500); });
		}
		catch (RoundOver&)
		{
			say("   the round stopped early: Notepad++ ended or stopped answering");
		}
		endNpp();
		if (g_boxes - boxes0)
			say("   %d message boxes were answered in this round", g_boxes - boxes0);
	}

	void listProfiles()
	{
		std::vector<std::wstring> v;
		listFiles(g_pgo, v);
		unsigned long long total = 0;
		int n = 0;
		for (const auto& f : v)
		{
			if (!endsWith(f, L".profraw"))
				continue;
			WIN32_FILE_ATTRIBUTE_DATA a = {};
			if (::GetFileAttributesExW(f.c_str(), GetFileExInfoStandard, &a))
				total += (static_cast<unsigned long long>(a.nFileSizeHigh) << 32) | a.nFileSizeLow;
			++n;
		}
		say("%d profile files in %s (%.1f MB)", n, u8(g_pgo).c_str(), total / 1048576.0);
	}
}

int wmain(int argc, wchar_t** argv)
{
	g_start = ::GetTickCount64();
	wchar_t self[MAX_PATH] = {};
	::GetModuleFileNameW(nullptr, self, MAX_PATH);
	const std::wstring here = parentOf(self);
	g_nppExe = here + L"\\notepad++.exe";
	g_samples = here + L"\\pgo-samples";
	std::vector<std::string> rounds;
	int minutes = 0;
	bool wait = true;
	for (int i = 1; i < argc; i++)
	{
		const std::wstring a = argv[i];
		if (a == L"--npp" && i + 1 < argc)
			g_nppExe = argv[++i];
		else if (a == L"--samples" && i + 1 < argc)
			g_samples = argv[++i];
		else if (a == L"--rounds" && i + 1 < argc)
		{
			std::string s = u8(argv[++i]) + ",";
			for (size_t p = 0, q; (q = s.find(',', p)) != std::string::npos; p = q + 1)
				if (q > p)
					rounds.push_back(s.substr(p, q - p));
		}
		else if (a == L"--minutes" && i + 1 < argc)
			minutes = _wtoi(argv[++i]);
		else if (a == L"--quick")
			g_quick = true;
		else if (a == L"--no-wait")
			wait = false;
		else if (a == L"--no-clipboard")
			g_clipboard = false;
		else
		{
			printf("npp-trainer [--npp <notepad++.exe>] [--samples <folder>] [--rounds dark,light,tones,plugins,start]\n"
				"            [--minutes <per round>] [--quick] [--no-wait] [--no-clipboard]\n");
			return 2;
		}
	}
	wchar_t full[MAX_PATH] = {};
	::GetFullPathNameW(g_nppExe.c_str(), MAX_PATH, full, nullptr);
	g_nppExe = full;
	g_nppDir = parentOf(g_nppExe);
	g_work = g_nppDir + L"\\pgo-work";
	g_files = g_work + L"\\files";
	g_pgo = g_nppDir + L"\\pgo";
	if (!isFile(g_nppExe) || !isDir(g_samples))
	{
		printf("needs notepad++.exe and the pgo-samples folder next to it (or --npp / --samples)\n");
		if (wait)
			getchar();
		return 1;
	}
	makeDirs(g_pgo);
	makeDirs(g_files);
	SYSTEMTIME t = {};
	::GetLocalTime(&t);
	wchar_t logName[80];
	swprintf(logName, 80, L"\\trainer-%04u%02u%02u-%02u%02u%02u.log", t.wYear, t.wMonth, t.wDay, t.wHour, t.wMinute, t.wSecond);
	_wfopen_s(&g_log, (g_pgo + logName).c_str(), L"w");
	say("Notepad++ RT PGO trainer: %s", u8(g_nppExe).c_str());
	say("please leave the tablet alone until it says done; it uses the clipboard too");

	::timeBeginPeriod(1);   // Sleep(1) is one millisecond, not 15.6 (the waits between the steps)
	makeGenerated();
	g_watching = true;
	HANDLE watch = ::CreateThread(nullptr, 0, watchdog, nullptr, 0, nullptr);

	const Round all[] = {
		{ "dark", true, 8, false, 20 },
		{ "light", false, 8, false, 14 },
		{ "tones", true, 9, false, 5 },
		{ "plugins", true, 8, true, 15 },
		{ "start", true, 8, false, 2 },
		{ "start", false, 8, true, 2 },
	};
	if (rounds.empty())
		rounds = g_quick ? std::vector<std::string>{ "dark" } : std::vector<std::string>{ "dark", "light", "tones", "plugins", "start" };
	for (const auto& want : rounds)
		for (const Round& r : all)
			if (want == r.name)
			{
				runRound(r, minutes);
				if (want == "start")
					continue;   // both start rounds (no plugins, with the plugins)
				break;
			}
	g_watching = false;
	if (watch)
	{
		::WaitForSingleObject(watch, 3000);
		::CloseHandle(watch);
	}
	::timeEndPeriod(1);
	listProfiles();
	say("done. now use this Notepad++ RT normally for a while if you like (open your files, your plugins), close it,");
	say("then zip the pgo folder (%s) and send it.", u8(g_pgo).c_str());
	if (g_log)
		fclose(g_log);
	if (wait)
	{
		printf("\npress Enter to close this window\n");
		getchar();
	}
	return 0;
}
