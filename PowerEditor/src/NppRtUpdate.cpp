// This file is part of Notepad++ RT, a port of Notepad++ to ARM32 Windows (Windows RT 8.1, Windows 10 ARM32).
// GPL-3.0-or-later, like Notepad++. See NppRtUpdate.h. Follows 7-Zip RT's UpdateCheck.cpp.

#include "NppRtUpdate.h"
#include "resource.h"
#include "json.hpp"

#include <commctrl.h>
#include <shellapi.h>
#include <winhttp.h>
#include <wincrypt.h>
#include <atomic>
#include <cstdio>
#include <memory>
#include <string>
#include <thread>
#include <vector>

#pragma comment(lib, "winhttp.lib")

namespace NppRtUpdate
{
	static constexpr wchar_t kRepo[] = L"hamed7ir/npp-rt";
	static constexpr wchar_t kRegPath[] = L"Software\\Notepad++ RT";
	static constexpr wchar_t kUninstallKey[] = L"Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\Notepad++ RT";
#if defined(_M_ARM)
	static constexpr wchar_t kCpu[] = L"arm32";
#elif defined(_M_ARM64)
	static constexpr wchar_t kCpu[] = L"arm64";
#elif defined(_WIN64)
	static constexpr wchar_t kCpu[] = L"x64";
#else
	static constexpr wchar_t kCpu[] = L"x86";
#endif
	static constexpr DWORD kInterval = 20 * 3600;            // "once a day": not again within 20 hours
	static constexpr size_t kMaxApi = 4u << 20;
	static constexpr size_t kMaxSetup = 128u << 20;
	static std::atomic<bool> g_busy{ false };

	struct Result
	{
		bool manual = false;
		bool ok = false;
		std::wstring error;
		std::wstring tag, page, notes, setupUrl, setupName, sha256;
		unsigned long long setupSize = 0;
	};

	static std::wstring env(const wchar_t* name)
	{
		wchar_t buf[1024] = {};
		const DWORD n = ::GetEnvironmentVariableW(name, buf, 1023);
		return n > 0 && n < 1023 ? std::wstring(buf) : std::wstring();
	}

	static std::wstring utf8ToW(const std::string& s)
	{
		if (s.empty())
			return {};
		const int n = ::MultiByteToWideChar(CP_UTF8, 0, s.data(), static_cast<int>(s.size()), nullptr, 0);
		std::wstring w(n, L'\0');
		::MultiByteToWideChar(CP_UTF8, 0, s.data(), static_cast<int>(s.size()), w.data(), n);
		return w;
	}

	static DWORD regDword(const wchar_t* name, DWORD def)
	{
		DWORD v = def, sz = sizeof(v);
		return ::RegGetValueW(HKEY_CURRENT_USER, kRegPath, name, RRF_RT_REG_DWORD, nullptr, &v, &sz) == ERROR_SUCCESS ? v : def;
	}

	static std::wstring regString(HKEY root, const wchar_t* key, const wchar_t* name)
	{
		wchar_t buf[1024] = {};
		DWORD sz = sizeof(buf) - sizeof(wchar_t);
		return ::RegGetValueW(root, key, name, RRF_RT_REG_SZ, nullptr, buf, &sz) == ERROR_SUCCESS ? std::wstring(buf) : std::wstring();
	}

	static void regSetDword(const wchar_t* name, DWORD v)
	{
		::RegSetKeyValueW(HKEY_CURRENT_USER, kRegPath, name, REG_DWORD, &v, sizeof(v));
	}

	static void regSetString(const wchar_t* name, const std::wstring& v)
	{
		::RegSetKeyValueW(HKEY_CURRENT_USER, kRegPath, name, REG_SZ, v.c_str(), static_cast<DWORD>((v.size() + 1) * sizeof(wchar_t)));
	}

	static DWORD nowUnix()
	{
		FILETIME ft{};
		::GetSystemTimeAsFileTime(&ft);
		const unsigned long long t = (static_cast<unsigned long long>(ft.dwHighDateTime) << 32) | ft.dwLowDateTime;
		return static_cast<DWORD>(t / 10000000ULL - 11644473600ULL);
	}

	// "8.9.9.1", "v8.9.9.1", "8.9.9.1.1" -> up to 6 numbers
	static std::vector<unsigned> parseVersion(const std::wstring& tag)
	{
		std::vector<unsigned> v;
		size_t i = (!tag.empty() && (tag[0] == L'v' || tag[0] == L'V')) ? 1 : 0;
		while (i < tag.size() && v.size() < 6)
		{
			if (tag[i] < L'0' || tag[i] > L'9')
				break;
			unsigned n = 0;
			while (i < tag.size() && tag[i] >= L'0' && tag[i] <= L'9')
				n = n * 10 + (tag[i++] - L'0');
			v.push_back(n);
			if (i < tag.size() && tag[i] == L'.')
				++i;
			else
				break;
		}
		return v;
	}

	static std::wstring currentVersion()
	{
		const std::wstring t = env(L"NPPRT_UPDATE_TAG");
		return t.empty() ? std::wstring(VERSION_PRODUCT_VALUE).c_str() : t;   // VERSION_PRODUCT_VALUE ends with "\0"
	}

	static bool isNewer(const std::wstring& tag)
	{
		auto a = parseVersion(tag), b = parseVersion(currentVersion());
		if (a.empty())
			return false;
		a.resize(6, 0);
		b.resize(6, 0);
		return a > b;
	}

	// GET into a string, or into a file when path is given; https (http only for the test switch)
	static bool httpGet(const std::wstring& url, size_t maxBytes, std::string* body, const std::wstring* path,
		std::wstring& err)
	{
		URL_COMPONENTS uc{};
		uc.dwStructSize = sizeof(uc);
		wchar_t host[256] = {}, upath[2048] = {};
		uc.lpszHostName = host;
		uc.dwHostNameLength = 255;
		uc.lpszUrlPath = upath;
		uc.dwUrlPathLength = 2047;
		if (!::WinHttpCrackUrl(url.c_str(), 0, 0, &uc))
		{
			err = L"bad address";
			return false;
		}
		const bool https = uc.nScheme == INTERNET_SCHEME_HTTPS;
		const std::wstring agent = std::wstring(L"Notepad++-RT/") + currentVersion();
		HINTERNET s = ::WinHttpOpen(agent.c_str(), WINHTTP_ACCESS_TYPE_DEFAULT_PROXY, WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS, 0);
		if (!s)
		{
			err = L"WinHttpOpen failed";
			return false;
		}
		DWORD protocols = 0x00000800 /* TLS 1.2 */ | 0x00000200 /* TLS 1.1 */;
		::WinHttpSetOption(s, WINHTTP_OPTION_SECURE_PROTOCOLS, &protocols, sizeof(protocols));
		bool ok = false;
		HINTERNET c = ::WinHttpConnect(s, host, uc.nPort, 0);
		HINTERNET r = c ? ::WinHttpOpenRequest(c, L"GET", upath, nullptr, WINHTTP_NO_REFERER, WINHTTP_DEFAULT_ACCEPT_TYPES,
			https ? WINHTTP_FLAG_SECURE : 0) : nullptr;
		FILE* f = nullptr;
		if (r && ::WinHttpSendRequest(r, L"Accept: application/vnd.github+json\r\n", static_cast<DWORD>(-1L), nullptr, 0, 0, 0)
			&& ::WinHttpReceiveResponse(r, nullptr))
		{
			DWORD status = 0, sz = sizeof(status);
			::WinHttpQueryHeaders(r, WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER, nullptr, &status, &sz, nullptr);
			if (status != 200)
				err = L"HTTP " + std::to_wstring(status);
			else
			{
				if (path)
					_wfopen_s(&f, path->c_str(), L"wb");
				size_t total = 0;
				ok = !path || f;
				std::vector<char> buf(65536);
				for (;;)
				{
					DWORD got = 0;
					if (!::WinHttpReadData(r, buf.data(), static_cast<DWORD>(buf.size()), &got))
					{
						ok = false;
						err = L"download interrupted";
						break;
					}
					if (got == 0)
						break;
					total += got;
					if (total > maxBytes)
					{
						ok = false;
						err = L"too big";
						break;
					}
					if (f)
						fwrite(buf.data(), 1, got, f);
					else if (body)
						body->append(buf.data(), got);
				}
			}
		}
		else if (err.empty())
			err = L"no connection (error " + std::to_wstring(::GetLastError()) + L")";
		if (f)
			fclose(f);
		if (r) ::WinHttpCloseHandle(r);
		if (c) ::WinHttpCloseHandle(c);
		::WinHttpCloseHandle(s);
		return ok;
	}

	static void checkThread(HWND hwnd, bool manual)
	{
		auto res = std::make_unique<Result>();
		res->manual = manual;
		std::wstring url = env(L"NPPRT_UPDATE_URL");
		if (url.empty())
			url = std::wstring(L"https://api.github.com/repos/") + kRepo + L"/releases/latest";
		std::string body;
		if (httpGet(url, kMaxApi, &body, nullptr, res->error))
		{
			try
			{
				const auto j = nlohmann::json::parse(body);
				res->tag = utf8ToW(j.value("tag_name", std::string()));
				res->page = utf8ToW(j.value("html_url", std::string()));
				res->notes = utf8ToW(j.value("body", std::string()));
				// GitHub renames release files with other characters than letters, digits, ".", "-" and "_" (the "++"),
				// so the Setup is found by the end of its name: <name>-RT-Setup-<tag>-<cpu>.exe. Its name is also the
				// file name of the download, so only those characters
				const std::wstring want = std::wstring(L"-RT-Setup-") + res->tag + L"-" + kCpu + L".exe";
				if (j.contains("assets") && j["assets"].is_array())
				{
					for (const auto& a : j["assets"])
					{
						const std::wstring name = utf8ToW(a.value("name", std::string()));
						if (name.size() <= want.size() || _wcsicmp(name.c_str() + name.size() - want.size(), want.c_str()) != 0 ||
							name.find_first_not_of(L"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._-") != std::wstring::npos ||
							name[0] == L'.')
							continue;
						res->setupName = name;
						res->setupUrl = utf8ToW(a.value("browser_download_url", std::string()));
						res->setupSize = a.value("size", 0ULL);
						const std::string d = a.value("digest", std::string());
						if (d.rfind("sha256:", 0) == 0)
							res->sha256 = utf8ToW(d.substr(7));
					}
				}
				res->ok = !res->tag.empty();
				if (!res->ok)
					res->error = L"no release found";
			}
			catch (...)
			{
				res->error = L"unexpected answer from GitHub";
			}
		}
		if (res->ok || !manual)
			regSetDword(L"UpdateLastCheck", nowUnix());
		if (!::PostMessage(hwnd, NPPM_INTERNAL_RTUPDATE, 0, reinterpret_cast<LPARAM>(res.get())))
			g_busy = false;
		else
			res.release();
	}

	static void start(HWND hwnd, bool manual)
	{
		bool expected = false;
		if (!g_busy.compare_exchange_strong(expected, true))
			return;
		std::thread(checkThread, hwnd, manual).detach();
	}

	void onStartup(HWND hwnd, bool autoCheckEnabled)
	{
		const bool test = !env(L"NPPRT_UPDATE_URL").empty() || !env(L"NPPRT_UPDATE_TAG").empty();
		if (!autoCheckEnabled && !test)
			return;
		const DWORD last = regDword(L"UpdateLastCheck", 0);
		if (!test && last && nowUnix() - last < kInterval)
			return;
		::SetTimer(hwnd, kTimerId, test ? 2000 : 20000, nullptr);   // the tablets are slow: let the start finish first
	}

	void onTimer(HWND hwnd)
	{
		::KillTimer(hwnd, kTimerId);
		start(hwnd, false);
	}

	void checkNow(HWND hwnd)
	{
		start(hwnd, true);
	}

	static bool installedWithSetup()
	{
		wchar_t exe[MAX_PATH] = {};
		::GetModuleFileNameW(nullptr, exe, MAX_PATH);
		std::wstring dir = exe;
		dir = dir.substr(0, dir.find_last_of(L'\\'));
		std::wstring loc = regString(HKEY_CURRENT_USER, kUninstallKey, L"InstallLocation");
		while (!loc.empty() && loc.back() == L'\\')
			loc.pop_back();
		return !loc.empty() && ::lstrcmpiW(loc.c_str(), dir.c_str()) == 0;
	}

	static std::wstring sha256File(const std::wstring& path)
	{
		std::wstring hex;
		HCRYPTPROV prov = 0;
		HCRYPTHASH h = 0;
		FILE* f = nullptr;
		if (_wfopen_s(&f, path.c_str(), L"rb") || !f)
			return hex;
		if (::CryptAcquireContextW(&prov, nullptr, nullptr, PROV_RSA_AES, CRYPT_VERIFYCONTEXT) &&
			::CryptCreateHash(prov, CALG_SHA_256, 0, 0, &h))
		{
			std::vector<BYTE> buf(65536);
			size_t n = 0;
			while ((n = fread(buf.data(), 1, buf.size(), f)) > 0)
				::CryptHashData(h, buf.data(), static_cast<DWORD>(n), 0);
			BYTE d[32] = {};
			DWORD dl = sizeof(d);
			if (::CryptGetHashParam(h, HP_HASHVAL, d, &dl, 0))
			{
				wchar_t x[3];
				for (DWORD i = 0; i < dl; ++i)
				{
					swprintf_s(x, L"%02x", d[i]);
					hex += x;
				}
			}
		}
		if (h) ::CryptDestroyHash(h);
		if (prov) ::CryptReleaseContext(prov, 0);
		fclose(f);
		return hex;
	}

	static void updateNow(HWND hwnd, const Result& r)
	{
		wchar_t tmp[MAX_PATH] = {};
		::GetTempPathW(MAX_PATH, tmp);
		std::wstring dir = std::wstring(tmp) + L"Notepad++ RT update";
		::CreateDirectoryW(dir.c_str(), nullptr);
		const std::wstring path = dir + L"\\" + r.setupName;
		std::wstring err;
		::SetCursor(::LoadCursor(nullptr, IDC_WAIT));
		bool ok = httpGet(r.setupUrl, kMaxSetup, nullptr, &path, err);
		if (ok)
		{
			WIN32_FILE_ATTRIBUTE_DATA fa{};
			const unsigned long long size = ::GetFileAttributesExW(path.c_str(), GetFileExInfoStandard, &fa)
				? (static_cast<unsigned long long>(fa.nFileSizeHigh) << 32) | fa.nFileSizeLow : 0;
			if (r.setupSize && size != r.setupSize)
			{
				ok = false;
				err = L"the download has the wrong size";
			}
			else if (r.sha256.empty() || ::lstrcmpiW(sha256File(path).c_str(), r.sha256.c_str()) != 0)
			{
				ok = false;
				err = L"the download does not match the SHA-256 GitHub lists for it";
			}
		}
		if (!ok)
		{
			::DeleteFileW(path.c_str());
			::MessageBoxW(hwnd, (L"The update could not be downloaded: " + err + L".\nThe release page opens instead.").c_str(),
				L"Notepad++ RT update", MB_OK | MB_ICONWARNING);
			::ShellExecuteW(hwnd, L"open", r.page.c_str(), nullptr, nullptr, SW_SHOWNORMAL);
			return;
		}
		if (reinterpret_cast<INT_PTR>(::ShellExecuteW(hwnd, L"open", path.c_str(), L"--update", dir.c_str(), SW_SHOWNORMAL)) > 32)
			::PostMessage(hwnd, WM_CLOSE, 0, 0);   // Setup waits for Notepad++ RT to close
	}

	void onResult(HWND hwnd, WPARAM, LPARAM lParam)
	{
		std::unique_ptr<Result> r(reinterpret_cast<Result*>(lParam));
		g_busy = false;
		if (!r)
			return;
		if (!r->ok)
		{
			if (r->manual)
				::MessageBoxW(hwnd, (L"Could not check for updates: " + r->error + L".").c_str(), L"Notepad++ RT update", MB_OK | MB_ICONWARNING);
			return;
		}
		if (!isNewer(r->tag))
		{
			if (r->manual)
				::MessageBoxW(hwnd, (L"Notepad++ RT " + currentVersion() + L" is the latest version.").c_str(), L"Notepad++ RT update",
					MB_OK | MB_ICONINFORMATION);
			return;
		}
		if (!r->manual && regString(HKEY_CURRENT_USER, kRegPath, L"UpdateSkip") == r->tag)
			return;
		const bool canInstall = installedWithSetup() && !r->setupUrl.empty() && !r->sha256.empty();
		std::wstring notes = r->notes;
		if (notes.size() > 3000)
			notes = notes.substr(0, 3000) + L"...";
		const std::wstring title = L"Notepad++ RT " + r->tag + L" is available";
		const std::wstring content = L"You have Notepad++ RT " + currentVersion() + L".";
		TASKDIALOG_BUTTON buttons[] = { { 1001, canInstall ? L"Update now" : L"Open the release page" },
			{ 1002, L"Skip this version" }, { IDCANCEL, L"Later" } };
		TASKDIALOGCONFIG tdc{};
		tdc.cbSize = sizeof(tdc);
		tdc.hwndParent = hwnd;
		tdc.dwFlags = TDF_ALLOW_DIALOG_CANCELLATION | TDF_EXPANDED_BY_DEFAULT | TDF_EXPAND_FOOTER_AREA;
		tdc.pszWindowTitle = L"Notepad++ RT update";
		tdc.pszMainIcon = TD_INFORMATION_ICON;
		tdc.pszMainInstruction = title.c_str();
		tdc.pszContent = content.c_str();
		tdc.pszExpandedInformation = notes.empty() ? nullptr : notes.c_str();
		tdc.pszExpandedControlText = L"Hide the release notes";
		tdc.pszCollapsedControlText = L"Show the release notes";
		tdc.cButtons = 3;
		tdc.pButtons = buttons;
		tdc.nDefaultButton = 1001;
		int pressed = IDCANCEL;
		if (FAILED(::TaskDialogIndirect(&tdc, &pressed, nullptr, nullptr)))
			pressed = ::MessageBoxW(hwnd, (title + L"\n" + content + L"\n\nOpen the release page?").c_str(), L"Notepad++ RT update",
				MB_YESNO | MB_ICONINFORMATION) == IDYES ? 1001 : IDCANCEL;
		if (pressed == 1001)
		{
			if (canInstall)
				updateNow(hwnd, *r);
			else
				::ShellExecuteW(hwnd, L"open", r->page.c_str(), nullptr, nullptr, SW_SHOWNORMAL);
		}
		else if (pressed == 1002)
			regSetString(L"UpdateSkip", r->tag);
	}
}
