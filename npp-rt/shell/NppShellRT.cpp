// NppShellRT.dll - the "Edit with Notepad++ RT" Explorer context menu for Notepad++ RT (ARM32 Windows: Windows RT
// 8.1, Windows 10 ARM32; x64 builds the same). GPL-3.0-or-later, like Notepad++.
//
// Upstream's nppShell is a C++/WinRT IExplorerCommand made for the Windows 11 menu (sparse package, WIL); RT 8.1
// and Windows 10 build 15035 use the classic menu, so this is a plain IShellExtInit + IContextMenu handler without
// WinRT: one menu item with the program icon (in the look's colour), and one notepad++.exe start with every selected file (Notepad++ RT
// hands them to a running copy). notepad++.exe is the one next to this DLL.
//
// Registration (Notepad++ RT's Setup does it, regsvr32 does the same): HKCU\Software\Classes\CLSID\{CLSID}
// (InprocServer32 = this DLL, Apartment) + HKCU\Software\Classes\*\shellex\ContextMenuHandlers\Notepad++ RT. When
// Explorer runs elevated (UAC off, built-in Administrator) Windows ignores per-user COM classes: then HKLM.

#include <windows.h>
#include <shlobj.h>
#include <shlwapi.h>
#include <olectl.h>
#include <strsafe.h>
#include <new>
#include <string>
#include <vector>

// {6C0B1F57-3E26-4B7A-9F4E-5D2A8C7E41B3}
static const CLSID CLSID_NppShellRT = { 0x6c0b1f57, 0x3e26, 0x4b7a, { 0x9f, 0x4e, 0x5d, 0x2a, 0x8c, 0x7e, 0x41, 0xb3 } };
static const wchar_t kClsid[] = L"{6C0B1F57-3E26-4B7A-9F4E-5D2A8C7E41B3}";
static const wchar_t kName[] = L"Notepad++ RT Shell Extension";
static const wchar_t kHandler[] = L"Notepad++ RT";
static const wchar_t kText[] = L"Edit with Notepad++ RT";
static const char kVerbA[] = "EditWithNotepadPlusPlusRT";
static const wchar_t kVerbW[] = L"EditWithNotepadPlusPlusRT";

static HINSTANCE g_module = nullptr;
static LONG g_objects = 0;
static LONG g_locks = 0;

static std::wstring moduleDir()
{
	wchar_t p[MAX_PATH] = {};
	::GetModuleFileNameW(g_module, p, MAX_PATH);
	std::wstring s = p;
	return s.substr(0, s.find_last_of(L'\\'));
}

// the program icon in the look's colour: IconColour (HKCU\Software\Notepad++ RT, written by Setup and by Notepad++ RT
// when its RT colour changes) picks it from NppRT-icons.dll next to this DLL (resource id (colour + 1) * 100 + 99,
// npp-rt\branding\make-icon-sets.py); without them, notepad++.exe's own icon
static HICON programIcon(int cx, int cy)
{
	DWORD colour = 0, size = sizeof(colour);
	if (::RegGetValueW(HKEY_CURRENT_USER, L"Software\\Notepad++ RT", L"IconColour", RRF_RT_REG_DWORD, nullptr, &colour, &size) ==
		ERROR_SUCCESS && colour <= 8)
	{
		const std::wstring dll = moduleDir() + L"\\NppRT-icons.dll";
		if (HMODULE m = ::LoadLibraryExW(dll.c_str(), nullptr, LOAD_LIBRARY_AS_DATAFILE | LOAD_LIBRARY_AS_IMAGE_RESOURCE))
		{
			HICON icon = static_cast<HICON>(::LoadImageW(m, MAKEINTRESOURCEW((colour + 1) * 100 + 99), IMAGE_ICON, cx, cy, 0));
			::FreeLibrary(m);
			if (icon)
				return icon;
		}
	}
	const std::wstring exe = moduleDir() + L"\\notepad++.exe";
	HICON icon = nullptr;
	if (::ExtractIconExW(exe.c_str(), 0, nullptr, &icon, 1) == 0)
		return nullptr;
	return icon;
}

// the program icon as a 32-bit premultiplied bitmap (what MENUITEMINFO.hbmpItem wants for a coloured icon)
static HBITMAP iconBitmap()
{
	const int cx = ::GetSystemMetrics(SM_CXSMICON), cy = ::GetSystemMetrics(SM_CYSMICON);
	HICON icon = programIcon(cx, cy);
	if (!icon)
		return nullptr;
	BITMAPINFO bi{};
	bi.bmiHeader.biSize = sizeof(bi.bmiHeader);
	bi.bmiHeader.biWidth = cx;
	bi.bmiHeader.biHeight = -cy;
	bi.bmiHeader.biPlanes = 1;
	bi.bmiHeader.biBitCount = 32;
	bi.bmiHeader.biCompression = BI_RGB;
	void* bits = nullptr;
	HDC dc = ::CreateCompatibleDC(nullptr);
	HBITMAP bmp = ::CreateDIBSection(dc, &bi, DIB_RGB_COLORS, &bits, nullptr, 0);
	if (bmp)
	{
		HGDIOBJ old = ::SelectObject(dc, bmp);
		::DrawIconEx(dc, 0, 0, icon, cx, cy, 0, nullptr, DI_NORMAL);
		::SelectObject(dc, old);
	}
	::DeleteDC(dc);
	::DestroyIcon(icon);
	return bmp;
}

class ContextMenu final : public IShellExtInit, public IContextMenu
{
	LONG _refs = 1;
	std::vector<std::wstring> _files;
	HBITMAP _bitmap = nullptr;
	UINT _first = 0;

public:
	ContextMenu() { ::InterlockedIncrement(&g_objects); }
	~ContextMenu()
	{
		if (_bitmap)
			::DeleteObject(_bitmap);
		::InterlockedDecrement(&g_objects);
	}

	// IUnknown
	STDMETHODIMP QueryInterface(REFIID riid, void** ppv) override
	{
		if (!ppv)
			return E_POINTER;
		*ppv = nullptr;
		if (riid == IID_IUnknown || riid == IID_IShellExtInit)
			*ppv = static_cast<IShellExtInit*>(this);
		else if (riid == IID_IContextMenu)
			*ppv = static_cast<IContextMenu*>(this);
		else
			return E_NOINTERFACE;
		AddRef();
		return S_OK;
	}
	STDMETHODIMP_(ULONG) AddRef() override { return static_cast<ULONG>(::InterlockedIncrement(&_refs)); }
	STDMETHODIMP_(ULONG) Release() override
	{
		const LONG r = ::InterlockedDecrement(&_refs);
		if (r == 0)
			delete this;
		return static_cast<ULONG>(r);
	}

	// IShellExtInit: the selected files (folders are left out: Notepad++ edits files)
	STDMETHODIMP Initialize(PCIDLIST_ABSOLUTE, IDataObject* data, HKEY) override
	{
		_files.clear();
		if (!data)
			return E_INVALIDARG;
		FORMATETC fe = { CF_HDROP, nullptr, DVASPECT_CONTENT, -1, TYMED_HGLOBAL };
		STGMEDIUM sm{};
		if (FAILED(data->GetData(&fe, &sm)))
			return E_INVALIDARG;
		HDROP drop = static_cast<HDROP>(::GlobalLock(sm.hGlobal));
		if (drop)
		{
			const UINT n = ::DragQueryFileW(drop, 0xFFFFFFFF, nullptr, 0);
			for (UINT i = 0; i < n; ++i)
			{
				wchar_t path[MAX_PATH * 4] = {};
				if (::DragQueryFileW(drop, i, path, ARRAYSIZE(path)) && !::PathIsDirectoryW(path))
					_files.push_back(path);
			}
			::GlobalUnlock(sm.hGlobal);
		}
		::ReleaseStgMedium(&sm);
		return _files.empty() ? E_FAIL : S_OK;
	}

	// IContextMenu
	STDMETHODIMP QueryContextMenu(HMENU menu, UINT index, UINT idFirst, UINT, UINT flags) override
	{
		if (flags & CMF_DEFAULTONLY)
			return MAKE_HRESULT(SEVERITY_SUCCESS, FACILITY_NULL, 0);
		_first = idFirst;
		MENUITEMINFOW mii{};
		mii.cbSize = sizeof(mii);
		mii.fMask = MIIM_STRING | MIIM_ID | MIIM_FTYPE;
		mii.fType = MFT_STRING;
		mii.wID = idFirst;
		mii.dwTypeData = const_cast<wchar_t*>(kText);
		if (!_bitmap)
			_bitmap = iconBitmap();
		if (_bitmap)
		{
			mii.fMask |= MIIM_BITMAP;
			mii.hbmpItem = _bitmap;
		}
		if (!::InsertMenuItemW(menu, index, TRUE, &mii))
			return HRESULT_FROM_WIN32(::GetLastError());
		return MAKE_HRESULT(SEVERITY_SUCCESS, FACILITY_NULL, 1);
	}

	STDMETHODIMP InvokeCommand(LPCMINVOKECOMMANDINFO ici) override
	{
		if (!ici)
			return E_INVALIDARG;
		if (HIWORD(ici->lpVerb))
		{
			// by verb name (ANSI or, with CMIC_MASK_UNICODE, the wide one)
			bool ours = ::lstrcmpiA(ici->lpVerb, kVerbA) == 0;
			if (!ours && ici->cbSize >= sizeof(CMINVOKECOMMANDINFOEX) && (ici->fMask & CMIC_MASK_UNICODE))
			{
				auto ex = reinterpret_cast<LPCMINVOKECOMMANDINFOEX>(ici);
				ours = ex->lpVerbW && HIWORD(ex->lpVerbW) && ::lstrcmpiW(ex->lpVerbW, kVerbW) == 0;
			}
			if (!ours)
				return E_FAIL;
		}
		else if (LOWORD(ici->lpVerb) != 0)
			return E_FAIL;
		const std::wstring exe = moduleDir() + L"\\notepad++.exe";
		std::wstring cmd = L"\"" + exe + L"\"";
		for (const auto& f : _files)
		{
			if (cmd.size() + f.size() + 3 > 32000)
				break;   // CreateProcess limit
			cmd += L" \"" + f + L"\"";
		}
		STARTUPINFOW si{};
		si.cb = sizeof(si);
		PROCESS_INFORMATION pi{};
		std::vector<wchar_t> buf(cmd.begin(), cmd.end());
		buf.push_back(0);
		if (!::CreateProcessW(exe.c_str(), buf.data(), nullptr, nullptr, FALSE, 0, nullptr, nullptr, &si, &pi))
			return HRESULT_FROM_WIN32(::GetLastError());
		::AllowSetForegroundWindow(pi.dwProcessId);
		::CloseHandle(pi.hThread);
		::CloseHandle(pi.hProcess);
		return S_OK;
	}

	STDMETHODIMP GetCommandString(UINT_PTR idCmd, UINT type, UINT*, LPSTR name, UINT cch) override
	{
		if (idCmd != 0)
			return E_INVALIDARG;
		switch (type)
		{
			case GCS_VERBW:
				return ::StringCchCopyW(reinterpret_cast<LPWSTR>(name), cch, kVerbW);
			case GCS_VERBA:
				return ::StringCchCopyA(name, cch, kVerbA);
			case GCS_HELPTEXTW:
				return ::StringCchCopyW(reinterpret_cast<LPWSTR>(name), cch, L"Opens the selected files in Notepad++ RT.");
			case GCS_HELPTEXTA:
				return ::StringCchCopyA(name, cch, "Opens the selected files in Notepad++ RT.");
			case GCS_VALIDATEA:
			case GCS_VALIDATEW:
				return S_OK;
			default:
				return E_INVALIDARG;
		}
	}
};

class Factory final : public IClassFactory
{
public:
	STDMETHODIMP QueryInterface(REFIID riid, void** ppv) override
	{
		if (!ppv)
			return E_POINTER;
		if (riid == IID_IUnknown || riid == IID_IClassFactory)
		{
			*ppv = static_cast<IClassFactory*>(this);
			AddRef();
			return S_OK;
		}
		*ppv = nullptr;
		return E_NOINTERFACE;
	}
	STDMETHODIMP_(ULONG) AddRef() override { ::InterlockedIncrement(&g_locks); return 2; }
	STDMETHODIMP_(ULONG) Release() override { ::InterlockedDecrement(&g_locks); return 1; }
	STDMETHODIMP CreateInstance(IUnknown* outer, REFIID riid, void** ppv) override
	{
		if (!ppv)
			return E_POINTER;
		*ppv = nullptr;
		if (outer)
			return CLASS_E_NOAGGREGATION;
		ContextMenu* m = new (std::nothrow) ContextMenu();
		if (!m)
			return E_OUTOFMEMORY;
		const HRESULT hr = m->QueryInterface(riid, ppv);
		m->Release();
		return hr;
	}
	STDMETHODIMP LockServer(BOOL lock) override
	{
		if (lock)
			::InterlockedIncrement(&g_locks);
		else
			::InterlockedDecrement(&g_locks);
		return S_OK;
	}
};

static Factory g_factory;

STDAPI DllGetClassObject(REFCLSID clsid, REFIID riid, void** ppv)
{
	if (clsid != CLSID_NppShellRT)
		return CLASS_E_CLASSNOTAVAILABLE;
	return g_factory.QueryInterface(riid, ppv);
}

STDAPI DllCanUnloadNow()
{
	return (g_objects == 0 && g_locks == 0) ? S_OK : S_FALSE;
}

// ── regsvr32 (Setup writes the same keys itself) ──
static bool explorerElevated()
{
	DWORD pid = 0;
	::GetWindowThreadProcessId(::GetShellWindow(), &pid);
	if (!pid)
		return false;
	HANDLE p = ::OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, pid);
	if (!p)
		return false;
	HANDLE tok = nullptr;
	TOKEN_ELEVATION te{};
	DWORD sz = 0;
	const bool elevated = ::OpenProcessToken(p, TOKEN_QUERY, &tok) &&
		::GetTokenInformation(tok, TokenElevation, &te, sizeof(te), &sz) && te.TokenIsElevated;
	if (tok)
		::CloseHandle(tok);
	::CloseHandle(p);
	return elevated;
}

static LSTATUS setString(HKEY root, const std::wstring& key, const wchar_t* name, const std::wstring& value)
{
	return ::RegSetKeyValueW(root, key.c_str(), name, REG_SZ, value.c_str(), static_cast<DWORD>((value.size() + 1) * sizeof(wchar_t)));
}

STDAPI DllRegisterServer()
{
	const HKEY root = explorerElevated() ? HKEY_LOCAL_MACHINE : HKEY_CURRENT_USER;
	wchar_t dll[MAX_PATH] = {};
	::GetModuleFileNameW(g_module, dll, MAX_PATH);
	const std::wstring clsidKey = std::wstring(L"Software\\Classes\\CLSID\\") + kClsid;
	if (setString(root, clsidKey, nullptr, kName) != ERROR_SUCCESS ||
		setString(root, clsidKey + L"\\InprocServer32", nullptr, dll) != ERROR_SUCCESS ||
		setString(root, clsidKey + L"\\InprocServer32", L"ThreadingModel", L"Apartment") != ERROR_SUCCESS ||
		setString(root, std::wstring(L"Software\\Classes\\*\\shellex\\ContextMenuHandlers\\") + kHandler, nullptr, kClsid) != ERROR_SUCCESS)
		return SELFREG_E_CLASS;
	if (root == HKEY_LOCAL_MACHINE)
		setString(root, L"Software\\Microsoft\\Windows\\CurrentVersion\\Shell Extensions\\Approved", kClsid, kName);
	::SHChangeNotify(SHCNE_ASSOCCHANGED, SHCNF_IDLIST, nullptr, nullptr);
	return S_OK;
}

STDAPI DllUnregisterServer()
{
	for (HKEY root : { HKEY_CURRENT_USER, HKEY_LOCAL_MACHINE })
	{
		::RegDeleteTreeW(root, (std::wstring(L"Software\\Classes\\CLSID\\") + kClsid).c_str());
		::RegDeleteKeyW(root, (std::wstring(L"Software\\Classes\\*\\shellex\\ContextMenuHandlers\\") + kHandler).c_str());
		HKEY k = nullptr;
		if (::RegOpenKeyExW(root, L"Software\\Microsoft\\Windows\\CurrentVersion\\Shell Extensions\\Approved", 0, KEY_SET_VALUE, &k) == ERROR_SUCCESS)
		{
			::RegDeleteValueW(k, kClsid);
			::RegCloseKey(k);
		}
	}
	::SHChangeNotify(SHCNE_ASSOCCHANGED, SHCNF_IDLIST, nullptr, nullptr);
	return S_OK;
}

BOOL WINAPI DllMain(HINSTANCE inst, DWORD reason, LPVOID)
{
	if (reason == DLL_PROCESS_ATTACH)
	{
		g_module = inst;
		::DisableThreadLibraryCalls(inst);
	}
	return TRUE;
}
