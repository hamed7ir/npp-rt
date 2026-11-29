// This file is part of Notepad++ RT, a port of Notepad++ to ARM32 Windows (Windows RT 8.1, Windows 10 ARM32).
// GPL-3.0-or-later, like Notepad++. See NppRtDark.h. The drawing follows 7-Zip RT's DarkTheme.cpp.

#include "NppRtDark.h"
#include "NppDarkMode.h"

#include <commctrl.h>
#include <uxtheme.h>
#include <string>
#include <vector>

namespace NppRtDark
{
	static constexpr UINT_PTR kSubclassId = 0x4E525444;   // "NRTD"
	static constexpr ULONG_PTR kMenuMagic = 0x4E520000;   // item data of a converted menu item: magic | index
	static bool g_ready = false;
	static HHOOK g_retHook = nullptr;
	static HHOOK g_cbtHook = nullptr;

	bool isActive()
	{
		return g_ready && NppDarkMode::isEnabled() && !NppDarkMode::isExperimentalSupported();
	}

	static void fill(HDC dc, const RECT& r, COLORREF c)
	{
		::SetBkColor(dc, c);
		::ExtTextOut(dc, 0, 0, ETO_OPAQUE, &r, nullptr, 0, nullptr);
	}

	static void frame(HDC dc, const RECT& r, COLORREF c)
	{
		RECT t = { r.left, r.top, r.right, r.top + 1 };
		fill(dc, t, c);
		t = { r.left, r.bottom - 1, r.right, r.bottom };
		fill(dc, t, c);
		t = { r.left, r.top, r.left + 1, r.bottom };
		fill(dc, t, c);
		t = { r.right - 1, r.top, r.right, r.bottom };
		fill(dc, t, c);
	}

	static bool isClass(HWND h, const wchar_t* name)
	{
		wchar_t c[64] = {};
		::GetClassName(h, c, 63);
		return ::_wcsicmp(c, name) == 0;
	}

	static int dpiOf(HDC dc)
	{
		const int d = dc ? ::GetDeviceCaps(dc, LOGPIXELSY) : 96;
		return d > 0 ? d : 96;
	}

	// ── popup menus ──
	struct MenuRec
	{
		HMENU menu = nullptr;
		UINT pos = 0;
		UINT type = 0;          // the item's own fType
		ULONG_PTR data = 0;     // the item's own dwItemData
		bool sub = false;
		bool open = false;      // still converted
		std::wstring text;
	};
	static std::vector<MenuRec> g_menuRecs;
	static HFONT g_menuFont = nullptr;

	static HFONT menuFont()
	{
		if (!g_menuFont)
		{
			NONCLIENTMETRICS ncm{};
			ncm.cbSize = sizeof(ncm);
			if (::SystemParametersInfo(SPI_GETNONCLIENTMETRICS, sizeof(ncm), &ncm, 0))
				g_menuFont = ::CreateFontIndirect(&ncm.lfMenuFont);
		}
		return g_menuFont ? g_menuFont : static_cast<HFONT>(::GetStockObject(DEFAULT_GUI_FONT));
	}

	static MenuRec* recFromData(ULONG_PTR data)
	{
		if ((data & 0xFFFF0000) != kMenuMagic)
			return nullptr;
		const size_t i = data & 0xFFFF;
		if (i >= g_menuRecs.size() || !g_menuRecs[i].open)
			return nullptr;
		return &g_menuRecs[i];
	}

	static HBRUSH g_menuBrush = nullptr;
	static COLORREF g_menuBrushColor = 0;

	static HBRUSH menuBrush()
	{
		const COLORREF c = NppDarkMode::getBackgroundColor();
		if (!g_menuBrush || g_menuBrushColor != c)
		{
			if (g_menuBrush)
				::DeleteObject(g_menuBrush);
			g_menuBrush = ::CreateSolidBrush(c);
			g_menuBrushColor = c;
		}
		return g_menuBrush;
	}

	static void convertMenu(HMENU menu)
	{
		const int n = ::GetMenuItemCount(menu);
		for (int i = 0; i < n && g_menuRecs.size() < 0xFFFF; ++i)
		{
			wchar_t text[512] = {};
			MENUITEMINFO mii{};
			mii.cbSize = sizeof(mii);
			mii.fMask = MIIM_FTYPE | MIIM_STRING | MIIM_BITMAP | MIIM_DATA | MIIM_SUBMENU | MIIM_CHECKMARKS;
			mii.dwTypeData = text;
			mii.cch = 511;
			if (!::GetMenuItemInfo(menu, static_cast<UINT>(i), TRUE, &mii))
				continue;
			if (mii.fType & (MFT_OWNERDRAW | MFT_BITMAP))
				continue;   // someone else draws it already
			if (mii.hbmpItem || mii.hbmpChecked || mii.hbmpUnchecked)
				continue;   // items with pictures stay as Windows draws them
			MenuRec r;
			r.menu = menu;
			r.pos = static_cast<UINT>(i);
			r.type = mii.fType;
			r.data = mii.dwItemData;
			r.sub = mii.hSubMenu != nullptr;
			r.open = true;
			r.text = text;
			g_menuRecs.push_back(r);
			MENUITEMINFO m2{};
			m2.cbSize = sizeof(m2);
			m2.fMask = MIIM_FTYPE | MIIM_DATA;
			m2.fType = mii.fType | MFT_OWNERDRAW;
			m2.dwItemData = kMenuMagic | (g_menuRecs.size() - 1);
			::SetMenuItemInfo(menu, static_cast<UINT>(i), TRUE, &m2);
		}
		MENUINFO mi{};
		mi.cbSize = sizeof(mi);
		mi.fMask = MIM_BACKGROUND;
		mi.hbrBack = menuBrush();
		::SetMenuInfo(menu, &mi);
	}

	static void revertMenu(HMENU menu)
	{
		bool anyOpen = false;
		for (auto& r : g_menuRecs)
		{
			if (!r.open)
				continue;
			if (r.menu != menu)
			{
				anyOpen = true;
				continue;
			}
			MENUITEMINFO m{};
			m.cbSize = sizeof(m);
			m.fMask = MIIM_FTYPE | MIIM_DATA;
			m.fType = r.type;
			m.dwItemData = r.data;
			if (!(r.type & MFT_SEPARATOR))
			{
				m.fMask |= MIIM_STRING;
				m.dwTypeData = r.text.data();
			}
			::SetMenuItemInfo(menu, r.pos, TRUE, &m);
			r.open = false;
		}
		MENUINFO mi{};
		mi.cbSize = sizeof(mi);
		mi.fMask = MIM_BACKGROUND;
		mi.hbrBack = nullptr;
		::SetMenuInfo(menu, &mi);
		if (!anyOpen)
			g_menuRecs.clear();
	}

	static void splitText(const std::wstring& t, std::wstring& label, std::wstring& accel)
	{
		const size_t tab = t.find(L'\t');
		label = tab == std::wstring::npos ? t : t.substr(0, tab);
		accel = tab == std::wstring::npos ? std::wstring() : t.substr(tab + 1);
	}

	// A menu opened by touch or pen gets taller items, like Windows' own menus do; these owner-drawn items are
	// measured here, so Windows can't add that space for them. GetCurrentInputMessageSource is Windows 8+ (RT 8.1,
	// Windows 10 ARM32): looked up, so the x64 build still starts on Windows 7.
	struct InputSource { DWORD deviceType; DWORD originId; };   // INPUT_MESSAGE_SOURCE
	static constexpr DWORD kImdtTouch = 0x4, kImdtPen = 0x8;    // IMDT_TOUCH, IMDT_PEN

	static bool menuByTouch()
	{
		using GetSource = BOOL (WINAPI*)(InputSource*);
		static const GetSource getSource = reinterpret_cast<GetSource>(
			::GetProcAddress(::GetModuleHandle(L"user32.dll"), "GetCurrentInputMessageSource"));
		InputSource src{};
		if (getSource && getSource(&src) && (src.deviceType == kImdtTouch || src.deviceType == kImdtPen))
			return true;
		// a mouse message Windows made from touch or pen carries MI_WP_SIGNATURE in its extra info
		return (static_cast<ULONG_PTR>(::GetMessageExtraInfo()) & 0xFFFFFF00) == 0xFF515700;
	}

	static bool measureItem(MEASUREITEMSTRUCT* mis)
	{
		const MenuRec* r = recFromData(mis->itemData);
		if (!r)
			return false;
		HDC dc = ::GetDC(nullptr);
		const int dpi = dpiOf(dc);
		const bool touch = menuByTouch();
		if (r->type & MFT_SEPARATOR)
		{
			mis->itemWidth = 0;
			mis->itemHeight = static_cast<UINT>(::MulDiv(touch ? 13 : 7, dpi, 96));
		}
		else
		{
			const HGDIOBJ old = ::SelectObject(dc, menuFont());
			std::wstring label, accel;
			splitText(r->text, label, accel);
			RECT a{}, b{};
			::DrawText(dc, label.c_str(), static_cast<int>(label.size()), &a, DT_SINGLELINE | DT_CALCRECT);
			if (!accel.empty())
				::DrawText(dc, accel.c_str(), static_cast<int>(accel.size()), &b, DT_SINGLELINE | DT_CALCRECT);
			const int itemH = (a.bottom - a.top) + ::MulDiv(touch ? 24 : 9, dpi, 96);
			mis->itemHeight = static_cast<UINT>(itemH);
			mis->itemWidth = static_cast<UINT>(itemH + (a.right - a.left) +
				(accel.empty() ? 0 : ::MulDiv(28, dpi, 96) + (b.right - b.left)) + ::MulDiv(24, dpi, 96));
			::SelectObject(dc, old);
		}
		::ReleaseDC(nullptr, dc);
		return true;
	}

	static bool drawItem(const DRAWITEMSTRUCT* dis)
	{
		const MenuRec* r = recFromData(dis->itemData);
		if (!r)
			return false;
		HDC dc = dis->hDC;
		const RECT rc = dis->rcItem;
		const int dpi = dpiOf(dc);
		const bool disabled = (dis->itemState & (ODS_GRAYED | ODS_DISABLED)) != 0;
		const bool sel = (dis->itemState & ODS_SELECTED) != 0;
		const COLORREF back = NppDarkMode::getBackgroundColor();
		if (r->type & MFT_SEPARATOR)
		{
			fill(dc, rc, back);
			RECT l = rc;
			l.left += ::MulDiv(6, dpi, 96);
			l.right -= ::MulDiv(6, dpi, 96);
			l.top = (rc.top + rc.bottom) / 2;
			l.bottom = l.top + 1;
			fill(dc, l, NppDarkMode::getEdgeColor());
			return true;
		}
		fill(dc, rc, sel && !disabled ? NppDarkMode::getHotBackgroundColor() : back);
		const int checkW = rc.bottom - rc.top;
		if (dis->itemState & ODS_CHECKED)
		{
			const int cx = rc.left + checkW / 2, cy = (rc.top + rc.bottom) / 2;
			const COLORREF c = disabled ? NppDarkMode::getDisabledTextColor() : NppDarkMode::getAccentColor(true);
			const int s = ::MulDiv(3, dpi, 96);
			if (r->type & MFT_RADIOCHECK)
			{
				for (int y = -s; y <= s; ++y)
				{
					int w = 0;
					while ((w + 1) * (w + 1) + y * y <= s * s + s)
						++w;
					RECT d = { cx - w, cy + y, cx + w + 1, cy + y + 1 };
					fill(dc, d, c);
				}
			}
			else
			{
				for (int k = 0; k <= s; ++k)
				{
					RECT d = { cx - 2 * s + k, cy + k - 1, cx - 2 * s + k + 2, cy + k + 1 };
					fill(dc, d, c);
				}
				for (int k = 0; k <= 2 * s; ++k)
				{
					RECT d = { cx - s + k, cy + s - k - 1, cx - s + k + 2, cy + s - k + 1 };
					fill(dc, d, c);
				}
			}
		}
		const HGDIOBJ old = ::SelectObject(dc, menuFont());
		::SetBkMode(dc, TRANSPARENT);
		::SetTextColor(dc, disabled ? NppDarkMode::getDisabledTextColor() : NppDarkMode::getTextColor());
		std::wstring label, accel;
		splitText(r->text, label, accel);
		const UINT pf = (dis->itemState & ODS_NOACCEL) ? DT_HIDEPREFIX : 0u;
		RECT tr = rc;
		tr.left += checkW;
		tr.right -= ::MulDiv(20, dpi, 96);
		::DrawText(dc, label.c_str(), static_cast<int>(label.size()), &tr, DT_SINGLELINE | DT_VCENTER | DT_LEFT | pf);
		if (!accel.empty())
			::DrawText(dc, accel.c_str(), static_cast<int>(accel.size()), &tr, DT_SINGLELINE | DT_VCENTER | DT_RIGHT | DT_NOPREFIX);
		::SelectObject(dc, old);
		if (r->sub)
		{
			// our own arrow, then the item is clipped out so Windows doesn't draw its black one over it
			const int cx = rc.right - ::MulDiv(12, dpi, 96), cy = (rc.top + rc.bottom) / 2;
			const int s = ::MulDiv(4, dpi, 96);
			const COLORREF c = disabled ? NppDarkMode::getDisabledTextColor() : NppDarkMode::getDarkerTextColor();
			for (int k = 0; k <= s; ++k)
			{
				RECT a1 = { cx - s / 2 + k - 1, cy - s + k, cx - s / 2 + k + 1, cy - s + k + 1 };
				RECT a2 = { cx - s / 2 + k - 1, cy + s - k, cx - s / 2 + k + 1, cy + s - k + 1 };
				fill(dc, a1, c);
				fill(dc, a2, c);
			}
			::ExcludeClipRect(dc, rc.left, rc.top, rc.right, rc.bottom);
		}
		return true;
	}

	static bool menuChar(WPARAM wParam, LPARAM lParam, LRESULT& result)
	{
		// owner-drawn items get no mnemonic handling from Windows: find "&x" in the open menu's items
		const HMENU menu = reinterpret_cast<HMENU>(lParam);
		const wchar_t ch = static_cast<wchar_t>(LOWORD(wParam));
		for (const auto& r : g_menuRecs)
		{
			if (!r.open || r.menu != menu)
				continue;
			const size_t amp = r.text.find(L'&');
			if (amp != std::wstring::npos && amp + 1 < r.text.size() &&
				::CharUpperW(reinterpret_cast<LPWSTR>(static_cast<UINT_PTR>(r.text[amp + 1]))) ==
				::CharUpperW(reinterpret_cast<LPWSTR>(static_cast<UINT_PTR>(ch))))
			{
				result = MAKELRESULT(r.pos, MNC_EXECUTE);
				return true;
			}
		}
		return false;
	}

	// the owner of a converted menu: answers the menu's owner-draw messages
	static LRESULT CALLBACK menuOwnerProc(HWND h, UINT msg, WPARAM wp, LPARAM lp, UINT_PTR, DWORD_PTR)
	{
		switch (msg)
		{
			case WM_MEASUREITEM:
			{
				auto mis = reinterpret_cast<MEASUREITEMSTRUCT*>(lp);
				if (mis && mis->CtlType == ODT_MENU && measureItem(mis))
					return TRUE;
				break;
			}
			case WM_DRAWITEM:
			{
				auto dis = reinterpret_cast<const DRAWITEMSTRUCT*>(lp);
				if (dis && dis->CtlType == ODT_MENU && drawItem(dis))
					return TRUE;
				break;
			}
			case WM_MENUCHAR:
			{
				LRESULT r = 0;
				if (menuChar(wp, lp, r))
					return r;
				break;
			}
			case WM_UNINITMENUPOPUP:
			{
				const LRESULT r = ::DefSubclassProc(h, msg, wp, lp);
				revertMenu(reinterpret_cast<HMENU>(wp));
				return r;
			}
			case WM_NCDESTROY:
				::RemoveWindowSubclass(h, menuOwnerProc, kSubclassId);
				break;
			default:
				break;
		}
		return ::DefSubclassProc(h, msg, wp, lp);
	}

	static void drawMenuArrows(HWND w, HDC dc, const RECT& w0, const RECT& c0);

	// the popup menu window (#32768): its border painted over in the dark colours
	static void paintMenuBorder(HWND h, HDC dcIn)
	{
		RECT wr{}, cr{};
		::GetWindowRect(h, &wr);
		::GetClientRect(h, &cr);
		::MapWindowPoints(h, nullptr, reinterpret_cast<POINT*>(&cr), 2);
		HDC dc = dcIn ? dcIn : ::GetWindowDC(h);
		if (!dc)
			return;
		RECT w0 = { 0, 0, wr.right - wr.left, wr.bottom - wr.top };
		RECT c0 = { cr.left - wr.left, cr.top - wr.top, cr.right - wr.left, cr.bottom - wr.top };
		const int saved = ::SaveDC(dc);
		::ExcludeClipRect(dc, c0.left, c0.top, c0.right, c0.bottom);
		fill(dc, w0, NppDarkMode::getBackgroundColor());
		frame(dc, w0, NppDarkMode::getEdgeColor());
		drawMenuArrows(h, dc, w0, c0);   // a long menu's scroll arrows are in this frame too (0016)
		::RestoreDC(dc, saved);
		if (!dcIn)
			::ReleaseDC(h, dc);
	}

	static void paintMenuArrows(HWND w);

	static LRESULT CALLBACK menuWndProc(HWND h, UINT msg, WPARAM wp, LPARAM lp, UINT_PTR, DWORD_PTR)
	{
		switch (msg)
		{
			case WM_PAINT: case WM_TIMER: case 0x0118 /* WM_SYSTIMER: scrolling over an arrow */:
			case 0x01E5 /* MN_SELECTITEM */:
			{
				// a long menu's scroll arrows: Windows draws them black again when it scrolls (0016)
				const LRESULT r = ::DefSubclassProc(h, msg, wp, lp);
				if (isActive())
					paintMenuArrows(h);
				return r;
			}
			case WM_NCPAINT:
			{
				const LRESULT r = ::DefSubclassProc(h, msg, wp, lp);
				if (isActive())
					paintMenuBorder(h, nullptr);
				return r;
			}
			case WM_PRINT:   // menu animations take a picture of the window first
			{
				const LRESULT r = ::DefSubclassProc(h, msg, wp, lp);
				if (isActive() && (lp & PRF_NONCLIENT))
					paintMenuBorder(h, reinterpret_cast<HDC>(wp));
				return r;
			}
			case WM_NCDESTROY:
				::RemoveWindowSubclass(h, menuWndProc, kSubclassId);
				break;
			default:
				break;
		}
		return ::DefSubclassProc(h, msg, wp, lp);
	}

	// ── the wheel in long menus (0010) ──
	// A menu taller than the screen scrolls only through the arrows at its ends; the wheel did nothing on RT 8.1 /
	// 15035 (the Plugins menu with all plugins). A message filter hook sees the wheel while a menu runs its loop and
	// selects the item a few rows past the shown ones: selecting an item scrolls it into view. Then the item under
	// the pointer is selected again, as if the pointer had moved. Light and dark mode alike.
	static HHOOK g_msgHook = nullptr;
	static int g_wheelRest = 0;
	static constexpr UINT kMnGetHMenu = 0x01E1;     // MN_GETHMENU: the menu shown in a menu window
	static constexpr UINT kMnSelectItem = 0x01E5;   // MN_SELECTITEM: selects an item by position, scrolling to it

	static bool selectable(HMENU m, int i)
	{
		MENUITEMINFO mii{};
		mii.cbSize = sizeof(mii);
		mii.fMask = MIIM_FTYPE;
		return ::GetMenuItemInfo(m, static_cast<UINT>(i), TRUE, &mii) && !(mii.fType & MFT_SEPARATOR);
	}

	// rows > 0: up, rows < 0: down
	static void scrollMenu(HWND w, int rows, POINT pt)
	{
		const HMENU m = reinterpret_cast<HMENU>(::SendMessage(w, kMnGetHMenu, 0, 0));
		const int n = m ? ::GetMenuItemCount(m) : 0;
		if (n <= 0 || rows == 0)
			return;
		// the first and the last item shown: MenuItemFromPoint knows the scroll position (GetMenuItemRect gives the
		// places before scrolling), probed from the top and the bottom edge inwards, past the scroll arrows if any
		RECT cr{};
		::GetClientRect(w, &cr);
		::MapWindowPoints(w, nullptr, reinterpret_cast<POINT*>(&cr), 2);
		const LONG x = (cr.left + cr.right) / 2, reach = (cr.bottom - cr.top) / 3;
		int first = -1, last = -1;
		for (LONG d = 1; d < reach && first < 0; d += 2)
			first = ::MenuItemFromPoint(nullptr, m, POINT{ x, cr.top + d });
		for (LONG d = 1; d < reach && last < 0; d += 2)
			last = ::MenuItemFromPoint(nullptr, m, POINT{ x, cr.bottom - d });
		if (first < 0 || last < 0 || (first == 0 && last == n - 1))
			return;   // all of it is shown: nothing to scroll
		int target = rows > 0 ? first - rows : last - rows;
		target = target < 0 ? 0 : (target > n - 1 ? n - 1 : target);
		const int step = rows > 0 ? -1 : 1;
		while (!selectable(m, target) && target + step >= 0 && target + step < n)
			target += step;
		if (!selectable(m, target))
			return;
		::SendMessage(w, kMnSelectItem, static_cast<WPARAM>(target), 0);
		const int under = ::MenuItemFromPoint(nullptr, m, pt);
		if (under >= 0 && under != target && selectable(m, under))
			::SendMessage(w, kMnSelectItem, static_cast<WPARAM>(under), 0);
	}

	// the scroll arrows of a long menu, in the accent colour (dim at the end it cannot scroll further to): Windows puts
	// them in the menu window's frame, above and below the client area, and draws them black; paintMenuBorder's dark
	// frame covered them, so nobody saw them on the dark menus (0016).
	static void drawMenuArrow(HDC dc, const RECT& r, bool up, bool enabled)
	{
		fill(dc, r, NppDarkMode::getBackgroundColor());
		const COLORREF c = enabled ? NppDarkMode::getAccentColor(true) : NppDarkMode::getDisabledEdgeColor();
		const int cx = (r.left + r.right) / 2, cy = (r.top + r.bottom) / 2;
		int s = (r.bottom - r.top) / 3;
		if (s < 3)
			s = 3;
		for (int k = 0; k < s; ++k)   // rows widening from the tip
		{
			const int y = up ? (cy - s / 2 + k) : (cy + s / 2 - k);
			const RECT t = { cx - k, y, cx + k + 1, y + 1 };
			fill(dc, t, c);
		}
	}

	// w0, c0: the window and its client area in window coordinates
	static void drawMenuArrows(HWND w, HDC dc, const RECT& w0, const RECT& c0)
	{
		const LONG bx = c0.left - w0.left;   // the border
		const LONG strip = ::MulDiv(8, dpiOf(dc), 96);
		const bool top = (c0.top - w0.top) - bx >= strip, bottom = (w0.bottom - c0.bottom) - bx >= strip;
		if (!top && !bottom)
			return;
		const HMENU m = reinterpret_cast<HMENU>(::SendMessage(w, kMnGetHMenu, 0, 0));
		const int n = m ? ::GetMenuItemCount(m) : 0;
		if (n <= 0)
			return;
		RECT sr{};
		::GetClientRect(w, &sr);
		::MapWindowPoints(w, nullptr, reinterpret_cast<POINT*>(&sr), 2);
		const LONG x = (sr.left + sr.right) / 2;
		const int first = ::MenuItemFromPoint(nullptr, m, POINT{ x, sr.top + 1 });
		const int last = ::MenuItemFromPoint(nullptr, m, POINT{ x, sr.bottom - 2 });
		if (top)
			drawMenuArrow(dc, RECT{ w0.left + bx, w0.top + bx, w0.right - bx, c0.top }, true, first > 0);
		if (bottom)
			drawMenuArrow(dc, RECT{ w0.left + bx, c0.bottom, w0.right - bx, w0.bottom - bx }, false, last >= 0 && last < n - 1);
	}

	static void paintMenuArrows(HWND w)
	{
		if (!::IsWindowVisible(w))
			return;
		RECT wr{}, cr{};
		::GetWindowRect(w, &wr);
		::GetClientRect(w, &cr);
		::MapWindowPoints(w, nullptr, reinterpret_cast<POINT*>(&cr), 2);
		HDC dc = ::GetWindowDC(w);
		if (!dc)
			return;
		const RECT w0 = { 0, 0, wr.right - wr.left, wr.bottom - wr.top };
		const RECT c0 = { cr.left - wr.left, cr.top - wr.top, cr.right - wr.left, cr.bottom - wr.top };
		drawMenuArrows(w, dc, w0, c0);
		::ReleaseDC(w, dc);
	}

	static BOOL CALLBACK menuArrowsOf(HWND w, LPARAM)
	{
		if (isClass(w, L"#32768") && ::IsWindowVisible(w))
			paintMenuArrows(w);
		return TRUE;
	}

	// a scroll bar being dragged: Windows draws it classic (light) from its drag loop, after our paints. The loop's
	// message filter (MSGF_SCROLLBAR) paints it dark again before each next message, and a timer once more after the
	// last one (0016). Defined with the scroll bar code below.
	static constexpr UINT_PTR kTrackTimer = 0x4E525431;   // "NRT1"
	static void repaintTracked(HWND h);

	static VOID CALLBACK trackTimerProc(HWND h, UINT, UINT_PTR id, DWORD)
	{
		::KillTimer(h, id);
		repaintTracked(h);
	}

	static LRESULT CALLBACK msgHook(int code, WPARAM wp, LPARAM lp)
	{
		const auto* msg = reinterpret_cast<const MSG*>(lp);
		if (code == MSGF_SCROLLBAR && msg && isActive())
		{
			const HWND h = ::GetCapture();
			if (h)
			{
				repaintTracked(h);
				::SetTimer(h, kTrackTimer, 20, trackTimerProc);
			}
		}
		if (code == MSGF_MENU && msg && isActive())   // the arrows again after the loop's own drawing
			::EnumThreadWindows(::GetCurrentThreadId(), menuArrowsOf, 0);
		if (code == MSGF_MENU && msg && msg->message == WM_MOUSEWHEEL)
		{
			const POINT pt = { static_cast<short>(LOWORD(msg->lParam)), static_cast<short>(HIWORD(msg->lParam)) };
			const HWND w = ::WindowFromPoint(pt);
			if (w && isClass(w, L"#32768"))
			{
				g_wheelRest += GET_WHEEL_DELTA_WPARAM(msg->wParam);
				const int notches = g_wheelRest / WHEEL_DELTA;
				g_wheelRest %= WHEEL_DELTA;
				UINT lines = 3;
				::SystemParametersInfo(SPI_GETWHEELSCROLLLINES, 0, &lines, 0);
				if (lines == 0)
					lines = 3;
				else if (lines > 10)   // also WHEEL_PAGESCROLL: some rows, not a whole page
					lines = 10;
				if (notches != 0)
					scrollMenu(w, notches * static_cast<int>(lines), pt);
				return TRUE;   // done: the menu loop drops the message
			}
		}
		return ::CallNextHookEx(g_msgHook, code, wp, lp);
	}

	static LRESULT CALLBACK retHook(int code, WPARAM wp, LPARAM lp)
	{
		if (code == HC_ACTION && isActive())
		{
			const auto* m = reinterpret_cast<const CWPRETSTRUCT*>(lp);
			if (m->message == WM_INITMENUPOPUP && HIWORD(m->lParam) == 0 && m->wParam)
			{
				// after the owner has filled the menu in: make it owner-drawn and answer for the owner
				DWORD_PTR ref = 0;
				if (!::GetWindowSubclass(m->hwnd, menuOwnerProc, kSubclassId, &ref))
					::SetWindowSubclass(m->hwnd, menuOwnerProc, kSubclassId, 0);
				convertMenu(reinterpret_cast<HMENU>(m->wParam));
			}
		}
		return ::CallNextHookEx(g_retHook, code, wp, lp);
	}

	static LRESULT CALLBACK ctlScrollProc(HWND h, UINT msg, WPARAM wp, LPARAM lp, UINT_PTR, DWORD_PTR);

	static bool isScrollBarControl(LPCWSTR cls, LONG_PTR style)
	{
		return cls && !IS_INTRESOURCE(cls) && ::lstrcmpiW(cls, L"ScrollBar") == 0 && !(style & (SBS_SIZEBOX | SBS_SIZEGRIP));
	}

	static LRESULT CALLBACK cbtHook(int code, WPARAM wp, LPARAM lp)
	{
		if (code == HCBT_CREATEWND && isActive())
		{
			const auto* c = reinterpret_cast<const CBT_CREATEWND*>(lp);
			const LPCWSTR cls = c && c->lpcs ? c->lpcs->lpszClass : nullptr;
			const bool isMenu = cls && (IS_INTRESOURCE(cls) ? reinterpret_cast<ULONG_PTR>(cls) == 0x8000
				: ::lstrcmpiW(cls, L"#32768") == 0);
			if (isMenu)
				::SetWindowSubclass(reinterpret_cast<HWND>(wp), menuWndProc, kSubclassId, 0);
			else if (cls && isScrollBarControl(cls, c->lpcs->style))   // a plugin's own scroll bar control
				::SetWindowSubclass(reinterpret_cast<HWND>(wp), ctlScrollProc, kSubclassId, 0);
		}
		return ::CallNextHookEx(g_cbtHook, code, wp, lp);
	}

	// ── scroll bars ──
	struct ScrollState
	{
		SCROLLINFO v{}, h{};
		HIMAGELIST lightChecks = nullptr;   // a list view's own check box images while ours are in (0014)
	};

	static void paintOneScrollBar(HWND h, HDC dc, LONG id, const RECT& wr)
	{
		SCROLLBARINFO sbi{};
		sbi.cbSize = sizeof(sbi);
		if (!::GetScrollBarInfo(h, id, &sbi))
			return;
		if (sbi.rgstate[0] & (STATE_SYSTEM_INVISIBLE | STATE_SYSTEM_OFFSCREEN))
			return;
		RECT r = sbi.rcScrollBar;
		::OffsetRect(&r, -wr.left, -wr.top);
		if (r.right <= r.left || r.bottom <= r.top)
			return;
		const bool vert = (id == OBJID_CLIENT) ? (::GetWindowLongPtr(h, GWL_STYLE) & SBS_VERT) != 0 : (id == OBJID_VSCROLL);
		const bool off = (sbi.rgstate[0] & STATE_SYSTEM_UNAVAILABLE) != 0;
		fill(dc, r, NppDarkMode::getBackgroundColor());
		const int btn = sbi.dxyLineButton;
		for (int a = 0; a < 2; ++a)
		{
			RECT ar = r;
			if (vert) { if (a == 0) ar.bottom = ar.top + btn; else ar.top = ar.bottom - btn; }
			else { if (a == 0) ar.right = ar.left + btn; else ar.left = ar.right - btn; }
			if (sbi.rgstate[a == 0 ? 1 : 5] & STATE_SYSTEM_PRESSED)
				fill(dc, ar, NppDarkMode::getHotBackgroundColor());
			const COLORREF c = off ? NppDarkMode::getDisabledEdgeColor() : NppDarkMode::getDisabledTextColor();
			const int cx = (ar.left + ar.right) / 2, cy = (ar.top + ar.bottom) / 2;
			int s = (vert ? (ar.right - ar.left) : (ar.bottom - ar.top)) / 5;
			if (s < 2)
				s = 2;
			for (int k = 0; k < s; ++k)
			{
				RECT t{};
				if (vert)
				{
					t.left = cx - k; t.right = cx + k + 1;
					t.top = (a == 0) ? cy - s / 2 + k : cy + s / 2 - k;
					t.bottom = t.top + 1;
				}
				else
				{
					t.top = cy - k; t.bottom = cy + k + 1;
					t.left = (a == 0) ? cx - s / 2 + k : cx + s / 2 - k;
					t.right = t.left + 1;
				}
				fill(dc, t, c);
			}
		}
		if (!off && sbi.xyThumbBottom > sbi.xyThumbTop)
		{
			if (sbi.rgstate[3] & STATE_SYSTEM_PRESSED)
			{
				// dragged: where the drag has it (nTrackPos), which SCROLLBARINFO may not show yet (0016)
				SCROLLINFO si{};
				si.cbSize = sizeof(si);
				si.fMask = SIF_ALL;
				const int bar = (id == OBJID_CLIENT) ? SB_CTL : (id == OBJID_VSCROLL ? SB_VERT : SB_HORZ);
				const int len = vert ? (r.bottom - r.top) : (r.right - r.left);
				const int thumb = sbi.xyThumbBottom - sbi.xyThumbTop;
				if (::GetScrollInfo(h, bar, &si) && (si.nMax - si.nMin + 1) - static_cast<int>(si.nPage) > 0)
				{
					const int room = len - 2 * btn - thumb;
					const int top = btn + ::MulDiv(room, si.nTrackPos - si.nMin, (si.nMax - si.nMin + 1) - static_cast<int>(si.nPage));
					sbi.xyThumbTop = top < btn ? btn : (top > len - btn - thumb ? len - btn - thumb : top);
					sbi.xyThumbBottom = sbi.xyThumbTop + thumb;
				}
			}
			RECT t = r;
			const int inset = (vert ? (r.right - r.left) : (r.bottom - r.top)) / 4;
			if (vert)
			{
				t.top = r.top + sbi.xyThumbTop;
				t.bottom = r.top + sbi.xyThumbBottom;
				t.left += inset;
				t.right -= inset;
			}
			else
			{
				t.left = r.left + sbi.xyThumbTop;
				t.right = r.left + sbi.xyThumbBottom;
				t.top += inset;
				t.bottom -= inset;
			}
			const bool pressed = (sbi.rgstate[3] & STATE_SYSTEM_PRESSED) != 0;
			fill(dc, t, pressed ? NppDarkMode::getAccentColor(true) : NppDarkMode::getEdgeColor());
		}
	}

	// tree and list views: their border (client edge) dark too (0014); Windows draws it light without the dark theme
	static bool darkBorder(HWND h)
	{
		return isClass(h, WC_TREEVIEW) || isClass(h, WC_LISTVIEW);
	}

	static void paintBorder(HWND h, HDC dc)
	{
		// the border's width from where the client area starts: GetWindowInfo leaves a client edge out
		RECT wr{};
		::GetWindowRect(h, &wr);
		POINT o{};
		::ClientToScreen(h, &o);
		const LONG bx = o.x - wr.left, by = o.y - wr.top;
		const LONG n = bx < by ? bx : by;
		RECT r = { 0, 0, wr.right - wr.left, wr.bottom - wr.top };
		for (LONG k = 0; k < n && k < 4 && r.right - r.left > 2 && r.bottom - r.top > 2; ++k)
		{
			frame(dc, r, k == 0 ? NppDarkMode::getEdgeColor() : NppDarkMode::getBackgroundColor());
			::InflateRect(&r, -1, -1);
		}
	}

	// the frame between the border and the client area that no scroll bar covers: a plugin can take room there
	// (ScrollMarks' bar beside the editor's scroll bar, shown with C++) and paint only part of it, which Windows had
	// filled light: a 14 px strip at 150 % on the Surface 2 (0016). Filled dark here, after Windows; a plugin that
	// paints its own part (its subclass comes after ours) paints over it.
	static void paintFrameRest(HWND h, HDC dc, const RECT& wr)
	{
		RECT cr{};
		::GetClientRect(h, &cr);
		POINT o{};
		::ClientToScreen(h, &o);
		const LONG bx = o.x - wr.left, by = o.y - wr.top;   // the left and top border; right and bottom are the same
		const RECT inner = { bx, by, (wr.right - wr.left) - bx, (wr.bottom - wr.top) - by };
		if (inner.right <= inner.left || inner.bottom <= inner.top)
			return;
		HRGN rest = ::CreateRectRgnIndirect(&inner);
		const RECT client = { bx, by, bx + cr.right, by + cr.bottom };
		HRGN part = ::CreateRectRgnIndirect(&client);
		::CombineRgn(rest, rest, part, RGN_DIFF);
		for (LONG id : { static_cast<LONG>(OBJID_VSCROLL), static_cast<LONG>(OBJID_HSCROLL) })
		{
			SCROLLBARINFO sbi{};
			sbi.cbSize = sizeof(sbi);
			if (::GetScrollBarInfo(h, id, &sbi) && !(sbi.rgstate[0] & (STATE_SYSTEM_INVISIBLE | STATE_SYSTEM_OFFSCREEN)))
			{
				RECT b = sbi.rcScrollBar;
				::OffsetRect(&b, -wr.left, -wr.top);
				::SetRectRgn(part, b.left, b.top, b.right, b.bottom);
				::CombineRgn(rest, rest, part, RGN_DIFF);
			}
		}
		HBRUSH brush = ::CreateSolidBrush(NppDarkMode::getBackgroundColor());
		::FillRgn(dc, rest, brush);
		::DeleteObject(brush);
		::DeleteObject(part);
		::DeleteObject(rest);
	}

	static void paintScrollBars(HWND h)
	{
		const LONG_PTR style = ::GetWindowLongPtr(h, GWL_STYLE);
		const bool border = darkBorder(h);
		if (!(style & (WS_VSCROLL | WS_HSCROLL)) && !border)
			return;
		HDC dc = ::GetWindowDC(h);
		if (!dc)
			return;
		if (border)
			paintBorder(h, dc);
		RECT wr{};
		::GetWindowRect(h, &wr);
		if (style & WS_VSCROLL)
			paintOneScrollBar(h, dc, OBJID_VSCROLL, wr);
		if (style & WS_HSCROLL)
			paintOneScrollBar(h, dc, OBJID_HSCROLL, wr);
		if ((style & (WS_VSCROLL | WS_HSCROLL)) == (WS_VSCROLL | WS_HSCROLL))
		{
			SCROLLBARINFO v{}, hz{};
			v.cbSize = hz.cbSize = sizeof(SCROLLBARINFO);
			if (::GetScrollBarInfo(h, OBJID_VSCROLL, &v) && ::GetScrollBarInfo(h, OBJID_HSCROLL, &hz)
				&& !(v.rgstate[0] & STATE_SYSTEM_INVISIBLE) && !(hz.rgstate[0] & STATE_SYSTEM_INVISIBLE))
			{
				RECT b = { v.rcScrollBar.left, hz.rcScrollBar.top, v.rcScrollBar.right, hz.rcScrollBar.bottom };
				::OffsetRect(&b, -wr.left, -wr.top);
				fill(dc, b, NppDarkMode::getBackgroundColor());
			}
		}
		paintFrameRest(h, dc, wr);
		::ReleaseDC(h, dc);
	}

	static bool scrollInfoChanged(HWND h, ScrollState* st)
	{
		SCROLLINFO v{}, hz{};
		v.cbSize = hz.cbSize = sizeof(SCROLLINFO);
		v.fMask = hz.fMask = SIF_ALL;
		if (!::GetScrollInfo(h, SB_VERT, &v))
			v = SCROLLINFO{};
		if (!::GetScrollInfo(h, SB_HORZ, &hz))
			hz = SCROLLINFO{};
		const bool changed = v.nPos != st->v.nPos || v.nPage != st->v.nPage || v.nMax != st->v.nMax || v.nMin != st->v.nMin
			|| v.nTrackPos != st->v.nTrackPos || hz.nPos != st->h.nPos || hz.nPage != st->h.nPage || hz.nMax != st->h.nMax
			|| hz.nMin != st->h.nMin || hz.nTrackPos != st->h.nTrackPos;
		st->v = v;
		st->h = hz;
		return changed;
	}

	// ── list views: header and check boxes (0014) ──
	static void paintHeader(HWND h, HDC dc)
	{
		RECT rc{};
		::GetClientRect(h, &rc);
		const int dpi = dpiOf(dc);
		fill(dc, rc, NppDarkMode::getBackgroundColor());
		const HFONT font = reinterpret_cast<HFONT>(::SendMessage(h, WM_GETFONT, 0, 0));
		const HGDIOBJ old = ::SelectObject(dc, font ? static_cast<HGDIOBJ>(font) : ::GetStockObject(DEFAULT_GUI_FONT));
		::SetBkMode(dc, TRANSPARENT);
		::SetTextColor(dc, NppDarkMode::getTextColor());
		const int n = Header_GetItemCount(h);
		for (int i = 0; i < n; ++i)
		{
			RECT ir{};
			if (!Header_GetItemRect(h, i, &ir))
				continue;
			wchar_t text[256] = {};
			HDITEM hdi{};
			hdi.mask = HDI_TEXT | HDI_FORMAT;
			hdi.pszText = text;
			hdi.cchTextMax = 255;
			Header_GetItem(h, i, &hdi);
			RECT tr = ir;
			tr.left += ::MulDiv(6, dpi, 96);
			tr.right -= ::MulDiv(6, dpi, 96);
			const UINT align = (hdi.fmt & HDF_RIGHT) ? DT_RIGHT : ((hdi.fmt & HDF_CENTER) ? DT_CENTER : DT_LEFT);
			::DrawText(dc, text, -1, &tr, DT_SINGLELINE | DT_VCENTER | DT_END_ELLIPSIS | DT_NOPREFIX | align);
			RECT d = { ir.right - 1, ir.top, ir.right, ir.bottom };
			fill(dc, d, NppDarkMode::getEdgeColor());
		}
		RECT b = { rc.left, rc.bottom - 1, rc.right, rc.bottom };
		fill(dc, b, NppDarkMode::getEdgeColor());
		::SelectObject(dc, old);
	}

	static LRESULT CALLBACK headerProc(HWND h, UINT msg, WPARAM wp, LPARAM lp, UINT_PTR, DWORD_PTR)
	{
		switch (msg)
		{
			case WM_NCDESTROY:
				::RemoveWindowSubclass(h, headerProc, kSubclassId);
				break;
			case WM_ERASEBKGND:
				if (isActive())
					return TRUE;
				break;
			case WM_PAINT:
				if (isActive())
				{
					PAINTSTRUCT ps{};
					HDC dc = ::BeginPaint(h, &ps);
					paintHeader(h, dc);
					::EndPaint(h, &ps);
					return 0;
				}
				break;
			case WM_PRINTCLIENT:
				if (isActive())
				{
					paintHeader(h, reinterpret_cast<HDC>(wp));
					return 0;
				}
				break;
			default:
				break;
		}
		return ::DefSubclassProc(h, msg, wp, lp);
	}

	// two state images (not checked, checked) the size of the list view's own, drawn in the dark colours on a
	// transparent background
	static HIMAGELIST makeDarkChecks(HWND lv, HIMAGELIST like)
	{
		int cx = 0, cy = 0;
		if (!like || !::ImageList_GetIconSize(like, &cx, &cy) || cx <= 0 || cy <= 0)
			cx = cy = ::GetSystemMetrics(SM_CXSMICON);
		HIMAGELIST il = ::ImageList_Create(cx, cy, ILC_COLOR24 | ILC_MASK, 2, 0);
		if (!il)
			return nullptr;
		HDC screen = ::GetDC(nullptr);
		HDC dc = ::CreateCompatibleDC(screen);
		HBITMAP bmp = ::CreateCompatibleBitmap(screen, cx * 2, cy);
		const HGDIOBJ oldBmp = ::SelectObject(dc, bmp);
		const COLORREF key = RGB(255, 0, 255);
		const RECT all = { 0, 0, cx * 2, cy };
		fill(dc, all, key);
		const int dpi = dpiOf(screen);
		int box = (cx < cy ? cx : cy) - 2 * ::MulDiv(1, dpi, 96);
		if (box < 7)
			box = cx < cy ? cx : cy;
		for (int k = 0; k < 2; ++k)
		{
			RECT b = { k * cx + (cx - box) / 2, (cy - box) / 2, 0, 0 };
			b.right = b.left + box;
			b.bottom = b.top + box;
			fill(dc, b, NppDarkMode::getCtrlBackgroundColor());
			frame(dc, b, NppDarkMode::getEdgeColor());
			if (k == 1)
			{
				// the check: a short stroke down, a long one up, two pixels thick
				const COLORREF c = NppDarkMode::getTextColor();
				const int s = box / 5 > 1 ? box / 5 : 1;
				const int x0 = b.left + box / 4, y0 = b.top + box / 2;
				for (int i = 0; i <= s; ++i)
				{
					RECT p = { x0 + i, y0 + i - 1, x0 + i + 1, y0 + i + 1 };
					fill(dc, p, c);
				}
				for (int i = 0; i <= 2 * s + 1; ++i)
				{
					RECT p = { x0 + s + i, y0 + s - i - 1, x0 + s + i + 1, y0 + s - i + 1 };
					fill(dc, p, c);
				}
			}
		}
		::SelectObject(dc, oldBmp);
		::ImageList_AddMasked(il, bmp, key);
		::DeleteObject(bmp);
		::DeleteDC(dc);
		::ReleaseDC(nullptr, screen);
		return il;
	}

	static void updateChecks(HWND lv, ScrollState* st, bool dark)
	{
		const bool checks = (ListView_GetExtendedListViewStyle(lv) & LVS_EX_CHECKBOXES) != 0;
		if (dark && checks && !st->lightChecks)
		{
			HIMAGELIST own = ListView_GetImageList(lv, LVSIL_STATE);
			HIMAGELIST ours = makeDarkChecks(lv, own);
			if (ours)
			{
				st->lightChecks = ListView_SetImageList(lv, ours, LVSIL_STATE);
				::InvalidateRect(lv, nullptr, TRUE);
			}
		}
		else if ((!dark || !checks) && st->lightChecks)
		{
			HIMAGELIST ours = ListView_SetImageList(lv, st->lightChecks, LVSIL_STATE);
			if (ours)
				::ImageList_Destroy(ours);
			st->lightChecks = nullptr;
			::InvalidateRect(lv, nullptr, TRUE);
		}
	}

	static void themeListView(HWND lv, ScrollState* st, bool dark)
	{
		const HWND hdr = ListView_GetHeader(lv);
		DWORD_PTR ref = 0;
		if (hdr && !::GetWindowSubclass(hdr, headerProc, kSubclassId, &ref))
			::SetWindowSubclass(hdr, headerProc, kSubclassId, 0);
		if (hdr)
			::InvalidateRect(hdr, nullptr, TRUE);
		if (st)
			updateChecks(lv, st, dark);
	}

	static LRESULT CALLBACK scrollProc(HWND h, UINT msg, WPARAM wp, LPARAM lp, UINT_PTR, DWORD_PTR ref)
	{
		auto* st = reinterpret_cast<ScrollState*>(ref);
		if (msg == WM_NCDESTROY)
		{
			::RemoveWindowSubclass(h, scrollProc, kSubclassId);
			if (st->lightChecks)   // ours are the list view's now and go with it; its own came back to us
				::ImageList_Destroy(st->lightChecks);
			delete st;
			return ::DefSubclassProc(h, msg, wp, lp);
		}
		const LRESULT r = ::DefSubclassProc(h, msg, wp, lp);
		if (msg == LVM_SETEXTENDEDLISTVIEWSTYLE)   // check boxes switched on later: it made new light images
		{
			updateChecks(h, st, isActive());
			return r;
		}
		if (!isActive())
			return r;
		bool repaint = false;
		switch (msg)
		{
			case WM_NCPAINT: case WM_VSCROLL: case WM_HSCROLL: case WM_MOUSEWHEEL: case 0x020E /* WM_MOUSEHWHEEL */:
			case WM_NCMOUSEMOVE: case WM_NCLBUTTONDOWN: case WM_NCLBUTTONUP: case WM_NCLBUTTONDBLCLK:
			case WM_CAPTURECHANGED: case WM_SIZE: case WM_ENABLE: case WM_SETFOCUS: case WM_KILLFOCUS:
			case WM_STYLECHANGED: case WM_WINDOWPOSCHANGED: case WM_SETREDRAW: case WM_THEMECHANGED:
				repaint = true;
				break;
			case WM_PAINT:   // list and tree views set their scroll bars again while they paint, and Windows draws
				repaint = darkBorder(h);   // them light even when nothing changed (0014)
				break;
			default:
				break;
		}
		if (scrollInfoChanged(h, st) || repaint)
			paintScrollBars(h);
		return r;
	}

	// A plugin's own scroll bar control (class ScrollBar, Dual Scrollbars ...): its DarkMode_Explorer theme only
	// exists from Windows 10 1809, so it stayed light. Painted like the other scroll bars; the control also draws
	// itself outside WM_PAINT while the mouse works it, so it is painted again after those messages.
	static void paintCtlScrollBar(HWND h, HDC dc)
	{
		POINT o{};
		::ClientToScreen(h, &o);
		const RECT origin = { o.x, o.y, o.x, o.y };
		paintOneScrollBar(h, dc, OBJID_CLIENT, origin);
	}

	static void repaintTracked(HWND h)
	{
		if (!h || !isActive())
			return;
		DWORD_PTR ref = 0;
		if (::GetWindowSubclass(h, scrollProc, kSubclassId, &ref))
			paintScrollBars(h);
		else if (::GetWindowSubclass(h, ctlScrollProc, kSubclassId, &ref))
		{
			HDC dc = ::GetDC(h);
			paintCtlScrollBar(h, dc);
			::ReleaseDC(h, dc);
		}
	}

	static LRESULT CALLBACK ctlScrollProc(HWND h, UINT msg, WPARAM wp, LPARAM lp, UINT_PTR, DWORD_PTR)
	{
		if (msg == WM_NCDESTROY)
		{
			::RemoveWindowSubclass(h, ctlScrollProc, kSubclassId);
			return ::DefSubclassProc(h, msg, wp, lp);
		}
		if (!isActive())
			return ::DefSubclassProc(h, msg, wp, lp);
		if (msg == WM_ERASEBKGND)
			return TRUE;
		if (msg == WM_PAINT)
		{
			PAINTSTRUCT ps{};
			HDC dc = ::BeginPaint(h, &ps);
			paintCtlScrollBar(h, dc);
			::EndPaint(h, &ps);
			return 0;
		}
		const LRESULT r = ::DefSubclassProc(h, msg, wp, lp);
		switch (msg)
		{
			case WM_LBUTTONDOWN: case WM_LBUTTONUP: case WM_LBUTTONDBLCLK: case WM_MOUSEMOVE: case WM_MOUSELEAVE:
			case WM_TIMER: case WM_CAPTURECHANGED: case WM_ENABLE: case WM_SIZE: case WM_SETFOCUS: case WM_KILLFOCUS:
			case WM_STYLECHANGED: case WM_THEMECHANGED: case SBM_SETPOS: case SBM_SETRANGE: case SBM_SETRANGEREDRAW:
			case SBM_SETSCROLLINFO: case SBM_ENABLE_ARROWS:
			{
				HDC dc = ::GetDC(h);
				paintCtlScrollBar(h, dc);
				::ReleaseDC(h, dc);
				break;
			}
			default:
				break;
		}
		return r;
	}

	static void themeTooltip(HWND h, bool dark)
	{
		if (dark)
		{
			::SetWindowTheme(h, L"", L"");
			::SendMessage(h, TTM_SETTIPBKCOLOR, NppDarkMode::getBackgroundColor(), 0);
			::SendMessage(h, TTM_SETTIPTEXTCOLOR, NppDarkMode::getTextColor(), 0);
		}
		else
		{
			::SetWindowTheme(h, nullptr, nullptr);
			::SendMessage(h, TTM_SETTIPBKCOLOR, ::GetSysColor(COLOR_INFOBK), 0);
			::SendMessage(h, TTM_SETTIPTEXTCOLOR, ::GetSysColor(COLOR_INFOTEXT), 0);
		}
	}

	void themeControl(HWND h)
	{
		if (!g_ready || !h || NppDarkMode::isExperimentalSupported())
			return;
		const bool dark = isActive();
		if (isClass(h, TOOLTIPS_CLASS))
		{
			themeTooltip(h, dark);
			return;
		}
		DWORD_PTR ref = 0;
		const bool has = ::GetWindowSubclass(h, scrollProc, kSubclassId, &ref) != FALSE;
		const bool list = isClass(h, WC_LISTVIEW);
		if (dark && !has)
		{
			::SetWindowTheme(h, L"", L"");   // classic scroll bars: no hover animation painting in between
			auto* st = new ScrollState;
			::SetWindowSubclass(h, scrollProc, kSubclassId, reinterpret_cast<DWORD_PTR>(st));
			if (list)
				themeListView(h, st, true);   // header and check boxes (0014)
		}
		else if (!dark && has)
		{
			auto* st = reinterpret_cast<ScrollState*>(ref);
			if (list)
				themeListView(h, st, false);
			::RemoveWindowSubclass(h, scrollProc, kSubclassId);
			delete st;
			::SetWindowTheme(h, nullptr, nullptr);
		}
		else
		{
			if (list && has)   // themed again (a dialog shown once more): check boxes made since then
				themeListView(h, reinterpret_cast<ScrollState*>(ref), dark);
			return;
		}
		::SetWindowPos(h, nullptr, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED);
	}

	// ── push buttons ──
	static COLORREF blend(COLORREF a, COLORREF b)
	{
		return RGB((GetRValue(a) + GetRValue(b)) / 2, (GetGValue(a) + GetGValue(b)) / 2, (GetBValue(a) + GetBValue(b)) / 2);
	}

	static void drawPushButton(HWND h, const NMCUSTOMDRAW* cd, bool isDefault, bool checked)
	{
		HDC dc = cd->hdc;
		const RECT rc = cd->rc;
		const UINT st = cd->uItemState;
		const bool disabled = (st & CDIS_DISABLED) != 0;
		const bool pressed = (st & CDIS_SELECTED) != 0 || checked;
		const bool hot = (st & CDIS_HOT) != 0;
		const bool focus = (st & CDIS_FOCUS) != 0;
		const COLORREF accent = NppDarkMode::getAccentColor(true);
		fill(dc, rc, NppDarkMode::getDlgBackgroundColor());
		RECT r = rc;
		::InflateRect(&r, -1, -1);
		fill(dc, r, disabled ? NppDarkMode::getDlgBackgroundColor() : pressed ? blend(NppDarkMode::getHotBackgroundColor(), accent)
			: hot ? NppDarkMode::getHotBackgroundColor() : NppDarkMode::getCtrlBackgroundColor());
		frame(dc, r, disabled ? NppDarkMode::getDisabledEdgeColor() : (isDefault || focus) ? accent : NppDarkMode::getEdgeColor());
		const HFONT font = reinterpret_cast<HFONT>(::SendMessage(h, WM_GETFONT, 0, 0));
		const HGDIOBJ oldFont = ::SelectObject(dc, font ? font : static_cast<HFONT>(::GetStockObject(DEFAULT_GUI_FONT)));
		::SetBkMode(dc, TRANSPARENT);
		::SetTextColor(dc, disabled ? NppDarkMode::getDisabledTextColor() : NppDarkMode::getTextColor());
		wchar_t text[256] = {};
		::GetWindowText(h, text, 255);
		RECT tr = r;
		::InflateRect(&tr, -4, -2);
		const LRESULT ui = ::SendMessage(h, WM_QUERYUISTATE, 0, 0);
		UINT fmt = DT_CENTER | ((ui & UISF_HIDEACCEL) ? DT_HIDEPREFIX : 0u);
		if (::GetWindowLongPtr(h, GWL_STYLE) & BS_MULTILINE)
		{
			RECT m = tr;
			::DrawText(dc, text, -1, &m, fmt | DT_WORDBREAK | DT_CALCRECT);
			tr.top += ((tr.bottom - tr.top) - (m.bottom - m.top)) / 2;
			fmt |= DT_WORDBREAK;
		}
		else
			fmt |= DT_SINGLELINE | DT_VCENTER;
		::DrawText(dc, text, -1, &tr, fmt);
		if (focus && !(ui & UISF_HIDEFOCUS))
		{
			RECT fr = r;
			::InflateRect(&fr, -3, -3);
			::SetTextColor(dc, NppDarkMode::getTextColor());
			::SetBkColor(dc, NppDarkMode::getDlgBackgroundColor());
			::DrawFocusRect(dc, &fr);
		}
		::SelectObject(dc, oldFont);
	}

	static const wchar_t kButtonProp[] = L"NppRtDarkButton";

	static LRESULT CALLBACK buttonParentProc(HWND h, UINT msg, WPARAM wp, LPARAM lp, UINT_PTR, DWORD_PTR)
	{
		if (msg == WM_NOTIFY && isActive())
		{
			auto cd = reinterpret_cast<const NMCUSTOMDRAW*>(lp);
			if (cd->hdr.code == NM_CUSTOMDRAW && ::GetProp(cd->hdr.hwndFrom, kButtonProp))
			{
				if (cd->dwDrawStage != CDDS_PREPAINT)
					return CDRF_DODEFAULT;
				const HWND b = cd->hdr.hwndFrom;
				const LONG_PTR style = ::GetWindowLongPtr(b, GWL_STYLE);
				const LONG_PTR type = style & BS_TYPEMASK;
				if (type == BS_PUSHBUTTON || type == BS_DEFPUSHBUTTON)
					drawPushButton(b, cd, type == BS_DEFPUSHBUTTON, false);
				else if (style & BS_PUSHLIKE)
					drawPushButton(b, cd, false, ::SendMessage(b, BM_GETCHECK, 0, 0) == BST_CHECKED);
				else
					return CDRF_DODEFAULT;
				return CDRF_SKIPDEFAULT;
			}
		}
		else if (msg == WM_NCDESTROY)
			::RemoveWindowSubclass(h, buttonParentProc, kSubclassId);
		return ::DefSubclassProc(h, msg, wp, lp);
	}

	void themeButton(HWND h)
	{
		if (!g_ready || !h || NppDarkMode::isExperimentalSupported())
			return;
		const LONG_PTR style = ::GetWindowLongPtr(h, GWL_STYLE);
		const LONG_PTR type = style & BS_TYPEMASK;
		const bool push = type == BS_PUSHBUTTON || type == BS_DEFPUSHBUTTON ||
			((style & BS_PUSHLIKE) && (type == BS_CHECKBOX || type == BS_AUTOCHECKBOX || type == BS_RADIOBUTTON ||
				type == BS_AUTORADIOBUTTON || type == BS_3STATE || type == BS_AUTO3STATE));
		if (!push)
			return;
		::SetProp(h, kButtonProp, reinterpret_cast<HANDLE>(1));
		const HWND parent = ::GetParent(h);
		DWORD_PTR ref = 0;
		if (parent && !::GetWindowSubclass(parent, buttonParentProc, kSubclassId, &ref))
			::SetWindowSubclass(parent, buttonParentProc, kSubclassId, 0);
		::InvalidateRect(h, nullptr, TRUE);
	}

	static BOOL CALLBACK childProc(HWND h, LPARAM)
	{
		const LONG_PTR style = ::GetWindowLongPtr(h, GWL_STYLE);
		if (style & (WS_VSCROLL | WS_HSCROLL))
			themeControl(h);
		wchar_t cls[16]{};
		::GetClassNameW(h, cls, 16);
		if (isScrollBarControl(cls, style))   // scroll bar controls made before dark mode was switched on
		{
			DWORD_PTR ref = 0;
			if (!::GetWindowSubclass(h, ctlScrollProc, kSubclassId, &ref))
				::SetWindowSubclass(h, ctlScrollProc, kSubclassId, 0);
			::InvalidateRect(h, nullptr, TRUE);
		}
		return TRUE;
	}

	void themeChildren(HWND parent)
	{
		if (g_ready && !NppDarkMode::isExperimentalSupported())
			::EnumChildWindows(parent, childProc, 0);
	}

	void init()
	{
		if (g_ready || NppDarkMode::isExperimentalSupported())
			return;
		g_ready = true;
		const DWORD tid = ::GetCurrentThreadId();
		g_retHook = ::SetWindowsHookEx(WH_CALLWNDPROCRET, retHook, nullptr, tid);
		g_cbtHook = ::SetWindowsHookEx(WH_CBT, cbtHook, nullptr, tid);
		g_msgHook = ::SetWindowsHookEx(WH_MSGFILTER, msgHook, nullptr, tid);   // the wheel in long menus (0010)
	}
}
