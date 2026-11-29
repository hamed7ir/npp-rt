// Notepad++ RT test only: does rt2.4 clang-cl compile SEH __try/__except for ARM32 (thumbv7a-windows), and does it
// catch an access violation in a called function pointer? (x64 run here; the ARM32 build is checked by compiling,
// linking and disassembling.)
#include <windows.h>
#include <cstdio>

typedef void (*Fn)(int*);

static void crash(int* p) { *p = 42; }

static int filter(EXCEPTION_POINTERS* ep, DWORD* code)
{
	*code = ep->ExceptionRecord->ExceptionCode;
	return EXCEPTION_EXECUTE_HANDLER;
}

static bool callGuarded(Fn f, int* p, DWORD* code)
{
	__try {
		f(p);
		return true;
	} __except (filter(GetExceptionInformation(), code)) {
		return false;
	}
}

int main()
{
	volatile Fn f = crash;
	DWORD code = 0;
	bool ok = callGuarded(f, nullptr, &code);
	std::printf("call returned normally: %d, exception 0x%08lX\n", ok, code);
	int x = 0;
	ok = callGuarded(f, &x, &code);
	std::printf("second call ok: %d, x = %d\n", ok, x);
	return 0;
}
