// NppRtTones.h - made by npp-rt\branding\make-themes.py (do not edit by hand)
// Notepad++ RT: the RT colour tones (7-Zip RT / Kodi RT palette). colorTone values 8..15 in config.xml.
#pragma once
#include <windows.h>

namespace NppRtTones
{
	struct Tone { const wchar_t* name; const wchar_t* themeFile; COLORREF accent;
		COLORREF background, softerBackground, hotBackground, pureBackground, errorBackground, text, darkerText,
			disabledText, linkText, edge, hotEdge, disabledEdge; };
	constexpr int firstTone = 8;
	constexpr int count = 8;
#define RT_BGR(x) static_cast<COLORREF>((((x) & 0xFF) << 16) | ((x) & 0xFF00) | (((x) >> 16) & 0xFF))
	constexpr Tone tones[count] = {
		{ L"Kodi RT purple", L"RT Purple.xml", RT_BGR(0xA24BFF), RT_BGR(0x1D0840), RT_BGR(0x2A1150), RT_BGR(0x4A1388), RT_BGR(0x1A0B33), RT_BGR(0xB00000), RT_BGR(0xEEE6FA), RT_BGR(0xCBB8E0), RT_BGR(0x8F7AAD), RT_BGR(0xC58FFF), RT_BGR(0x4A1388), RT_BGR(0xA24BFF), RT_BGR(0x37165A) },
		{ L"Blue", L"RT Blue.xml", RT_BGR(0x3D8BFF), RT_BGR(0x081E40), RT_BGR(0x112A50), RT_BGR(0x134288), RT_BGR(0x0B1B33), RT_BGR(0xB00000), RT_BGR(0xE6EEFA), RT_BGR(0xB8C8E0), RT_BGR(0x7A8EAD), RT_BGR(0x8FBCFF), RT_BGR(0x134288), RT_BGR(0x3D8BFF), RT_BGR(0x16325A) },
		{ L"Teal", L"RT Teal.xml", RT_BGR(0x25DAC9), RT_BGR(0x103834), RT_BGR(0x1A4743), RT_BGR(0x24776F), RT_BGR(0x112D2B), RT_BGR(0xB00000), RT_BGR(0xE9F7F6), RT_BGR(0xBEDAD8), RT_BGR(0x81A5A2), RT_BGR(0x9FEFE7), RT_BGR(0x24776F), RT_BGR(0x25DAC9), RT_BGR(0x20504C) },
		{ L"Green", L"RT Green.xml", RT_BGR(0x3CCF6E), RT_BGR(0x13351F), RT_BGR(0x1D432A), RT_BGR(0x2A7142), RT_BGR(0x132B1B), RT_BGR(0xB00000), RT_BGR(0xEAF6EE), RT_BGR(0xC0D8C8), RT_BGR(0x84A38E), RT_BGR(0xA5E9BC), RT_BGR(0x2A7142), RT_BGR(0x3CCF6E), RT_BGR(0x244C32) },
		{ L"Orange", L"RT Orange.xml", RT_BGR(0xFF8A2B), RT_BGR(0x402108), RT_BGR(0x502D11), RT_BGR(0x884713), RT_BGR(0x331D0B), RT_BGR(0xB00000), RT_BGR(0xFAEFE6), RT_BGR(0xE0CAB8), RT_BGR(0xAD917A), RT_BGR(0xFFC18F), RT_BGR(0x884713), RT_BGR(0xFF8A2B), RT_BGR(0x5A3516) },
		{ L"Red", L"RT Red.xml", RT_BGR(0xFF4D5E), RT_BGR(0x40080D), RT_BGR(0x501117), RT_BGR(0x88131E), RT_BGR(0x330B0F), RT_BGR(0xB00000), RT_BGR(0xFAE6E8), RT_BGR(0xE0B8BB), RT_BGR(0xAD7A7F), RT_BGR(0xFF8F9A), RT_BGR(0x88131E), RT_BGR(0xFF4D5E), RT_BGR(0x5A161D) },
		{ L"Pink", L"RT Pink.xml", RT_BGR(0xFF5FB7), RT_BGR(0x400827), RT_BGR(0x501134), RT_BGR(0x881353), RT_BGR(0x330B21), RT_BGR(0xB00000), RT_BGR(0xFAE6F1), RT_BGR(0xE0B8CE), RT_BGR(0xAD7A96), RT_BGR(0xFF8FCD), RT_BGR(0x881353), RT_BGR(0xFF5FB7), RT_BGR(0x5A163B) },
		{ L"Gray", L"RT Gray.xml", RT_BGR(0x9AA0A6), RT_BGR(0x222426), RT_BGR(0x2E3032), RT_BGR(0x4A4E51), RT_BGR(0x1E1F20), RT_BGR(0xB00000), RT_BGR(0xEFF0F1), RT_BGR(0xCBCCCD), RT_BGR(0x929395), RT_BGR(0xC3C7CA), RT_BGR(0x4A4E51), RT_BGR(0x9AA0A6), RT_BGR(0x36383A) },
	};
#undef RT_BGR
}
