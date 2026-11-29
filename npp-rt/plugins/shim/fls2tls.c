/* Notepad++ RT: every plugin links the C runtime statically (/MT), and each runtime copy takes fiber-local storage
 * indexes (one for the UCRT, one for vcruntime). Windows before 10 19H1 - Windows RT 8.1 and Windows 10 ARM32
 * build 15035 - has 128 FLS indexes per process: with all the plugins of the list loaded at start, the runtimes
 * of the plugins after about the 60th get none, and Windows refuses those plugins ("A dynamic link library (DLL)
 * initialization routine failed"). Thread-local storage has 1088 indexes.
 *
 * This object is linked into every plugin. It defines the import slots __imp_FlsAlloc ... itself, and the linker
 * takes those before kernel32.lib's, so the plugin's runtime gets TLS where it asks for FLS. The FLS callback
 * (free a thread's runtime data when the thread ends) is not needed: the static runtime frees that data itself
 * at DLL_THREAD_DETACH (__acrt_thread_detach, __vcrt_thread_detach). Notepad++ uses no fibers.
 *
 * vcruntime does not import the FLS functions: it looks them up with GetProcAddress and uses TLS when that fails
 * (crt\src\vcruntime\winapi_downlevel.cpp). So each plugin still took one FLS index: in the kit 10 device run they
 * ran out at about the 118th plugin, and the graphics driver loaded later crashed without one. So this object also
 * defines the import slot of GetProcAddress: the four FLS names are "not found", everything else goes to the real
 * GetProcAddress. The plugin's own import slot of GetProcAddress is this one, so the real one comes from
 * KERNELBASE's export table (kernel32's as a fallback). It also defines the plain symbol GetProcAddress (the import
 * thunk): SQLite keeps the function's address in a static table, which refers to that symbol, and without this
 * definition the linker pulls kernel32.lib's import member, whose __imp_GetProcAddress collides with this one.
 */
#define GetProcAddress rt_GetProcAddress_as_windows_h_declares_it   /* the definition below is ours */
#include <windows.h>
#undef GetProcAddress

static DWORD WINAPI rt_FlsAlloc(PFLS_CALLBACK_FUNCTION callback)
{
	(void)callback;
	return TlsAlloc();   /* TLS_OUT_OF_INDEXES == FLS_OUT_OF_INDEXES */
}

static BOOL WINAPI rt_FlsFree(DWORD index)
{
	return TlsFree(index);
}

static PVOID WINAPI rt_FlsGetValue(DWORD index)
{
	/* TlsGetValue sets the last error to 0 when it succeeds; FlsGetValue leaves it alone */
	DWORD const lastError = GetLastError();
	PVOID const value = TlsGetValue(index);
	if (value != NULL || GetLastError() == ERROR_SUCCESS)
		SetLastError(lastError);
	return value;
}

static BOOL WINAPI rt_FlsSetValue(DWORD index, PVOID value)
{
	return TlsSetValue(index, value);
}

DWORD (WINAPI *__imp_FlsAlloc)(PFLS_CALLBACK_FUNCTION) = rt_FlsAlloc;
BOOL (WINAPI *__imp_FlsFree)(DWORD) = rt_FlsFree;
PVOID (WINAPI *__imp_FlsGetValue)(DWORD) = rt_FlsGetValue;
BOOL (WINAPI *__imp_FlsSetValue)(DWORD, PVOID) = rt_FlsSetValue;

typedef FARPROC (WINAPI *rt_GetProcAddress_t)(HMODULE, LPCSTR);
static rt_GetProcAddress_t rt_realGetProcAddress;

static int rt_same(const char *a, const char *b)
{
	while (*a && *a == *b)
	{
		++a;
		++b;
	}
	return *a == *b;
}

/* a named export of a loaded module (no forwarders); on ARM the RVA carries the Thumb bit already */
static FARPROC rt_export(HMODULE module, const char *name)
{
	const BYTE *base = (const BYTE *)module;
	const IMAGE_NT_HEADERS *nt;
	const IMAGE_DATA_DIRECTORY *dir;
	const IMAGE_EXPORT_DIRECTORY *exp;
	const DWORD *names, *functions;
	const WORD *ordinals;
	DWORD i;
	if (!base || ((const IMAGE_DOS_HEADER *)base)->e_magic != IMAGE_DOS_SIGNATURE)
		return NULL;
	nt = (const IMAGE_NT_HEADERS *)(base + ((const IMAGE_DOS_HEADER *)base)->e_lfanew);
	dir = &nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_EXPORT];
	if (!dir->VirtualAddress)
		return NULL;
	exp = (const IMAGE_EXPORT_DIRECTORY *)(base + dir->VirtualAddress);
	names = (const DWORD *)(base + exp->AddressOfNames);
	ordinals = (const WORD *)(base + exp->AddressOfNameOrdinals);
	functions = (const DWORD *)(base + exp->AddressOfFunctions);
	for (i = 0; i < exp->NumberOfNames; ++i)
	{
		if (rt_same((const char *)(base + names[i]), name))
		{
			DWORD const rva = functions[ordinals[i]];
			if (rva >= dir->VirtualAddress && rva < dir->VirtualAddress + dir->Size)
				return NULL;
			return (FARPROC)(base + rva);
		}
	}
	return NULL;
}

static FARPROC WINAPI rt_GetProcAddress(HMODULE module, LPCSTR name)
{
	rt_GetProcAddress_t real = rt_realGetProcAddress;
	if (((ULONG_PTR)name >> 16) != 0 && name[0] == 'F' && name[1] == 'l' && name[2] == 's' &&
		(rt_same(name, "FlsAlloc") || rt_same(name, "FlsFree") || rt_same(name, "FlsGetValue") ||
		 rt_same(name, "FlsSetValue")))
	{
		SetLastError(ERROR_PROC_NOT_FOUND);
		return NULL;
	}
	if (!real)
	{
		real = (rt_GetProcAddress_t)rt_export(GetModuleHandleW(L"kernelbase.dll"), "GetProcAddress");
		if (!real)
			real = (rt_GetProcAddress_t)rt_export(GetModuleHandleW(L"kernel32.dll"), "GetProcAddress");
		if (!real)
		{
			SetLastError(ERROR_PROC_NOT_FOUND);
			return NULL;
		}
		rt_realGetProcAddress = real;   /* the same value from every thread */
	}
	return real(module, name);
}

FARPROC (WINAPI *__imp_GetProcAddress)(HMODULE, LPCSTR) = rt_GetProcAddress;

FARPROC WINAPI GetProcAddress(HMODULE module, LPCSTR name)
{
	return rt_GetProcAddress(module, name);
}
