// This file is part of Notepad++ RT, a port of Notepad++ to ARM32 Windows (Windows RT 8.1, Windows 10 ARM32).
// GPL-3.0-or-later, like Notepad++. See NppRtIcons.h; the re-pointing follows 7-Zip RT's IconColours.cpp.

#include "NppRtIcons.h"
#include "NppDarkMode.h"
#include "Parameters.h"
#include "resource.h"

#include <shlobj.h>
#include <string>
#include <vector>

namespace NppRtIcons
{
	static constexpr int kClassic = 8;
	static constexpr int kAppIcon = 99;
	static const wchar_t kIconsDll[] = L"NppRT-icons.dll";
	static const wchar_t kAppKey[] = L"Software\\Notepad++ RT";
	static const wchar_t kUninstallKey[] = L"Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\Notepad++ RT";
	static const wchar_t kProgIdPrefix[] = L"Notepad++RT.";   // Setup's "Open with" types
	static HICON g_big = nullptr;
	static HICON g_small = nullptr;

	static int iconId(int colour, int n)
	{
		return (colour + 1) * 100 + n;
	}

	static std::wstring exeDir()   // with the backslash at its end
	{
		wchar_t p[MAX_PATH] = {};
		::GetModuleFileNameW(nullptr, p, MAX_PATH);
		std::wstring s = p;
		return s.substr(0, s.find_last_of(L'\\') + 1);
	}

	static bool sameText(const std::wstring& a, const std::wstring& b)
	{
		return ::CompareStringOrdinal(a.c_str(), static_cast<int>(a.size()), b.c_str(), static_cast<int>(b.size()), TRUE) == CSTR_EQUAL;
	}

	static bool readString(HKEY root, const wchar_t* key, const wchar_t* name, std::wstring& out)
	{
		wchar_t buf[1024] = {};
		DWORD size = sizeof(buf);
		if (::RegGetValueW(root, key, name, RRF_RT_REG_SZ, nullptr, buf, &size) != ERROR_SUCCESS)
			return false;
		out = buf;
		return true;
	}

	int colour()
	{
		const int tone = static_cast<int>(NppParameters::getInstance().getNppGUI()._darkmode._colorTone);
		if (NppDarkMode::isEnabled() && NppDarkMode::isRtTone(tone))
			return tone - NppDarkMode::rtFirstTone;
		return kClassic;
	}

	// the title bar, taskbar and Alt+Tab icon
	static void setWindowIcons(HWND main, const std::wstring& dll, int c)
	{
		const int bx = ::GetSystemMetrics(SM_CXICON), by = ::GetSystemMetrics(SM_CYICON);
		const int sx = ::GetSystemMetrics(SM_CXSMICON), sy = ::GetSystemMetrics(SM_CYSMICON);
		HICON iconBig = nullptr, iconSmall = nullptr;
		if (HMODULE m = ::LoadLibraryExW(dll.c_str(), nullptr, LOAD_LIBRARY_AS_DATAFILE | LOAD_LIBRARY_AS_IMAGE_RESOURCE))
		{
			iconBig = static_cast<HICON>(::LoadImageW(m, MAKEINTRESOURCEW(iconId(c, kAppIcon)), IMAGE_ICON, bx, by, 0));
			iconSmall = static_cast<HICON>(::LoadImageW(m, MAKEINTRESOURCEW(iconId(c, kAppIcon)), IMAGE_ICON, sx, sy, 0));
			::FreeLibrary(m);
		}
		if (!iconBig || !iconSmall)   // no NppRT-icons.dll: the program's own icon
		{
			if (iconBig)
				::DestroyIcon(iconBig);
			if (iconSmall)
				::DestroyIcon(iconSmall);
			const HINSTANCE self = ::GetModuleHandleW(nullptr);
			iconBig = static_cast<HICON>(::LoadImageW(self, MAKEINTRESOURCEW(IDI_M30ICON), IMAGE_ICON, bx, by, 0));
			iconSmall = static_cast<HICON>(::LoadImageW(self, MAKEINTRESOURCEW(IDI_M30ICON), IMAGE_ICON, sx, sy, 0));
		}
		::SendMessageW(main, WM_SETICON, ICON_BIG, reinterpret_cast<LPARAM>(iconBig));
		::SendMessageW(main, WM_SETICON, ICON_SMALL, reinterpret_cast<LPARAM>(iconSmall));
		if (g_big)
			::DestroyIcon(g_big);
		if (g_small)
			::DestroyIcon(g_small);
		g_big = iconBig;
		g_small = iconSmall;
	}

	// "C:\folder\NppRT-icons.dll",-305 (quotes optional) -> the icon's number n (5), when it points at this dll
	static int ourIconNumber(const std::wstring& value, const std::wstring& dll)
	{
		const size_t comma = value.find_last_of(L',');
		if (comma == std::wstring::npos || comma == 0)
			return -1;
		std::wstring path = value.substr(0, comma);
		if (path.size() >= 2 && path.front() == L'"' && path.back() == L'"')
			path = path.substr(1, path.size() - 2);
		if (!sameText(path, dll))
			return -1;
		const int index = _wtoi(value.c_str() + comma + 1);
		return index <= -100 ? (-index) % 100 : -1;
	}

	// a shortcut to this notepad++.exe gets the program icon in the colour
	static void repointShortcut(const std::wstring& lnk, const std::wstring& exe, const std::wstring& dll, int id)
	{
		if (::GetFileAttributesW(lnk.c_str()) == INVALID_FILE_ATTRIBUTES)
			return;
		IShellLinkW* link = nullptr;
		if (FAILED(::CoCreateInstance(CLSID_ShellLink, nullptr, CLSCTX_INPROC_SERVER, IID_IShellLinkW, reinterpret_cast<void**>(&link))) || !link)
			return;
		IPersistFile* file = nullptr;
		if (SUCCEEDED(link->QueryInterface(IID_IPersistFile, reinterpret_cast<void**>(&file))) && file)
		{
			wchar_t target[MAX_PATH] = {}, icon[MAX_PATH] = {};
			int index = 0;
			if (SUCCEEDED(file->Load(lnk.c_str(), STGM_READWRITE)) && SUCCEEDED(link->GetPath(target, MAX_PATH, nullptr, 0)) &&
				sameText(target, exe))
			{
				const bool same = SUCCEEDED(link->GetIconLocation(icon, MAX_PATH, &index)) && index == -id && sameText(icon, dll);
				if (!same && SUCCEEDED(link->SetIconLocation(dll.c_str(), -id)) && SUCCEEDED(file->Save(lnk.c_str(), TRUE)))
					::SHChangeNotify(SHCNE_UPDATEITEM, SHCNF_PATHW, lnk.c_str(), nullptr);
			}
			file->Release();
		}
		link->Release();
	}

	static std::wstring folder(int csidl)   // with the backslash at its end, or empty
	{
		wchar_t buf[MAX_PATH] = {};
		if (::SHGetFolderPathW(nullptr, csidl, nullptr, 0, buf) != S_OK)
			return std::wstring();
		std::wstring s = buf;
		if (!s.empty() && s.back() != L'\\')
			s += L'\\';
		return s;
	}

	// the "Open with" types: their DefaultIcon keeps its type's icon, in the colour
	static void repointTypes(const std::wstring& dll, int c)
	{
		HKEY classes = nullptr;
		if (::RegOpenKeyExW(HKEY_CURRENT_USER, L"Software\\Classes", 0, KEY_READ, &classes) != ERROR_SUCCESS)
			return;
		std::vector<std::wstring> names;
		wchar_t name[256];
		for (DWORD i = 0;; ++i)
		{
			DWORD len = 256;
			if (::RegEnumKeyExW(classes, i, name, &len, nullptr, nullptr, nullptr, nullptr) != ERROR_SUCCESS)
				break;
			if (::_wcsnicmp(name, kProgIdPrefix, wcslen(kProgIdPrefix)) == 0)
				names.push_back(name);
		}
		for (const auto& n : names)
		{
			const std::wstring key = n + L"\\DefaultIcon";
			std::wstring value;
			if (!readString(classes, key.c_str(), nullptr, value))
				continue;
			const int number = ourIconNumber(value, dll);
			if (number < 0)
				continue;
			const std::wstring v = L"\"" + dll + L"\",-" + std::to_wstring(iconId(c, number));
			if (v != value)
				::RegSetKeyValueW(classes, key.c_str(), nullptr, REG_SZ, v.c_str(), static_cast<DWORD>((v.size() + 1) * sizeof(wchar_t)));
		}
		::RegCloseKey(classes);
	}

	// a registry value of the form path,index that points at this dll: the program icon in the colour
	static void repointValue(const wchar_t* key, const wchar_t* name, const std::wstring& dll, int c)
	{
		std::wstring value;
		if (!readString(HKEY_CURRENT_USER, key, name, value) || ourIconNumber(value, dll) != kAppIcon)
			return;
		const std::wstring v = dll + L",-" + std::to_wstring(iconId(c, kAppIcon));
		if (v != value)
			::RegSetKeyValueW(HKEY_CURRENT_USER, key, name, REG_SZ, v.c_str(), static_cast<DWORD>((v.size() + 1) * sizeof(wchar_t)));
	}

	void apply(HWND main)
	{
		if (!main)
			return;
		const int c = colour();
		const std::wstring dir = exeDir();
		const std::wstring dll = dir + kIconsDll;
		setWindowIcons(main, dll, c);

		// the rest only in the copy Setup installed
		std::wstring installed;
		if (::GetFileAttributesW(dll.c_str()) == INVALID_FILE_ATTRIBUTES || !readString(HKEY_CURRENT_USER, kAppKey, L"Path", installed))
			return;
		if (!installed.empty() && installed.back() != L'\\')
			installed += L'\\';
		if (!sameText(installed, dir))
			return;
		DWORD saved = 0xFFFFFFFF, size = sizeof(saved);
		::RegGetValueW(HKEY_CURRENT_USER, kAppKey, L"IconColour", RRF_RT_REG_DWORD, nullptr, &saved, &size);
		const bool changed = saved != static_cast<DWORD>(c);
		if (changed)   // the file types (a scan of all of HKCU\Software\Classes) and the rest: when the colour changed
		{
			const DWORD cv = static_cast<DWORD>(c);
			::RegSetKeyValueW(HKEY_CURRENT_USER, kAppKey, L"IconColour", REG_DWORD, &cv, sizeof(cv));
			repointTypes(dll, c);
			repointValue(L"Software\\Notepad++ RT\\Capabilities", L"ApplicationIcon", dll, c);
			repointValue(kUninstallKey, L"DisplayIcon", dll, c);
		}

		// the shortcuts and taskbar pins at every start: a pin made earlier (kit 14 had the original icon) or an update
		// over an older copy; each is written only when its icon differs
		const std::wstring exe = dir + L"notepad++.exe";
		const int id = iconId(c, kAppIcon);
		const std::wstring programs = folder(CSIDL_PROGRAMS), desktop = folder(CSIDL_DESKTOPDIRECTORY);
		if (!programs.empty())
			repointShortcut(programs + L"Notepad++ RT.lnk", exe, dll, id);
		if (!desktop.empty())
			repointShortcut(desktop + L"Notepad++ RT.lnk", exe, dll, id);
		std::wstring pins = folder(CSIDL_APPDATA);
		if (!pins.empty())
		{
			pins += L"Microsoft\\Internet Explorer\\Quick Launch\\User Pinned\\TaskBar\\";
			WIN32_FIND_DATAW fd{};
			const HANDLE h = ::FindFirstFileW((pins + L"*.lnk").c_str(), &fd);
			if (h != INVALID_HANDLE_VALUE)
			{
				do
					repointShortcut(pins + fd.cFileName, exe, dll, id);
				while (::FindNextFileW(h, &fd));
				::FindClose(h);
			}
		}
		if (changed)
			::SHChangeNotify(SHCNE_ASSOCCHANGED, SHCNF_IDLIST, nullptr, nullptr);
	}
}
