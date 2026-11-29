// fileicons.exe - draws Notepad++ RT's file type icons (a host tool of npp-rt\branding\make-icon-sets.py, x64).
// GPL-3.0-or-later, like Notepad++.
//
// Each job draws one image with GDI+ and writes it as raw RGBA (not premultiplied, top row first, size * size * 4):
// a page with a folded corner and pale blue ruled lines, a band in the colour at its foot (Notepad++'s icon has green
// grass there), the type's label in white on the band (32 px and up) and the chameleon above it (48 px and up).
//   fileicons.exe <jobs file>     one job per line, tab separated: <out.raw> <size> <label or -> <RRGGBB> <badge.png or ->

#define NOMINMAX
#include <windows.h>
#include <algorithm>
using std::max;
using std::min;
#include <gdiplus.h>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>

using namespace Gdiplus;

static Color rgb(unsigned v, BYTE a = 255)
{
	return Color(a, static_cast<BYTE>((v >> 16) & 255), static_cast<BYTE>((v >> 8) & 255), static_cast<BYTE>(v & 255));
}

static unsigned mix(unsigned a, unsigned b, double t)   // a * (1 - t) + b * t
{
	unsigned r = 0;
	for (int s = 0; s <= 16; s += 8)
		r |= static_cast<unsigned>(std::lround(((a >> s) & 255) * (1 - t) + ((b >> s) & 255) * t)) << s;
	return r;
}

// the page outline as a polygon, inset by d pixels. The 45 degree fold's edge moves d along its normal, so it meets
// the inset top and right edges (sqrt 2 - 1) * d further out than the corner points.
static void pagePath(GraphicsPath& p, float L, float T, float R, float B, float fold, float d)
{
	const float k = d * 0.41421356f;
	const PointF pts[5] = { PointF(L + d, T + d), PointF(R - fold - k, T + d), PointF(R - d, T + fold + k),
	                        PointF(R - d, B - d), PointF(L + d, B - d) };
	p.AddPolygon(pts, 5);
}

static void render(int S, const std::wstring& label, unsigned colour, const std::wstring& badge, std::vector<BYTE>& out)
{
	Bitmap bmp(S, S, PixelFormat32bppARGB);
	Graphics g(&bmp);
	g.SetSmoothingMode(SmoothingModeAntiAlias);
	g.SetPixelOffsetMode(PixelOffsetModeHalf);
	g.SetInterpolationMode(InterpolationModeHighQualityBicubic);
	g.SetCompositingQuality(CompositingQualityHighQuality);
	g.Clear(Color(0, 0, 0, 0));

	// the page, on whole pixels so its edges stay sharp
	const float L = std::floor(S * 0.16f), R = std::ceil(S * 0.84f), T = std::floor(S * 0.03f), B = std::ceil(S * 0.97f);
	const float fold = std::round(S * 0.24f);
	const float line = S <= 48 ? 1.0f : std::round(S / 48.0f);   // outline width
	GraphicsPath outer, inner;
	pagePath(outer, L, T, R, B, fold, 0);
	pagePath(inner, L, T, R, B, fold, line);
	SolidBrush edge(rgb(0x8c8c8c));
	g.FillPath(&edge, &outer);
	SolidBrush paper(rgb(0xfdfdfd));   // flat fills: they keep the PNG images small (NppRT-icons.dll's size)
	g.FillPath(&paper, &inner);

	Region clip(&inner);
	g.SetClip(&clip);
	const float bandTop = std::round(T + (B - T) * (S >= 32 ? 0.60f : 0.58f));
	// pale blue ruled lines above the band, as on Notepad++'s icon page
	if (S >= 24)
	{
		SolidBrush rule(rgb(0xc3d3ea));
		const float step = std::max(3.0f, std::round(S / 10.0f));
		const float th = S >= 96 ? std::round(S / 96.0f) : 1.0f;
		for (float y = T + fold + step * 0.5f; y + th < bandTop - step * 0.4f; y += step)
			g.FillRectangle(&rule, L + line + 1, std::round(y), (R - L) - 2 * line - 2, th);
	}
	// the band: the colour (Notepad++'s grass), with a lighter edge at its top
	SolidBrush band(rgb(colour));
	g.FillRectangle(&band, L, bandTop, R - L, B - bandTop);
	SolidBrush lit(rgb(mix(colour, 0xffffff, 0.35)));
	g.FillRectangle(&lit, L, bandTop, R - L, std::max(1.0f, std::round(S / 40.0f)));
	g.ResetClip();

	// the folded corner
	{
		PointF tri[3] = { PointF(R - fold, T), PointF(R - fold, T + fold), PointF(R, T + fold) };
		SolidBrush f(rgb(0xdedede));
		g.FillPolygon(&f, tri, 3);
		Pen p(rgb(0x8c8c8c), line);
		g.DrawLine(&p, PointF(R - fold + line / 2, T), PointF(R - fold + line / 2, T + fold - line / 2));
		g.DrawLine(&p, PointF(R - fold, T + fold - line / 2), PointF(R, T + fold - line / 2));
	}

	// the chameleon above the band
	if (S >= 48 && badge != L"-")
	{
		Bitmap cham(badge.c_str());
		if (cham.GetLastStatus() == Ok)
		{
			const float room = bandTop - T - line * 2;
			const float w = std::min(room * 0.92f, (R - L) * 0.70f);
			const float h = w * cham.GetHeight() / std::max(1u, cham.GetWidth());
			g.DrawImage(&cham, RectF(L + line + (R - L) * 0.06f, T + line + (room - h) * 0.55f, w, h));
		}
	}

	// the label on the band, as large as it fits
	if (S >= 32 && label != L"-")
	{
		g.SetTextRenderingHint(S <= 48 ? TextRenderingHintAntiAliasGridFit : TextRenderingHintAntiAlias);
		FontFamily fam(L"Segoe UI");
		const float bw = (R - L) - 2 * line - std::max(2.0f, S * 0.04f), bh = (B - bandTop) - line;
		float em = bh * 0.78f;
		StringFormat fmt(StringFormat::GenericTypographic());
		fmt.SetAlignment(StringAlignmentCenter);
		fmt.SetLineAlignment(StringAlignmentCenter);
		for (; em > 4; em -= 0.5f)
		{
			Font f(&fam, em, FontStyleBold, UnitPixel);
			RectF box;
			g.MeasureString(label.c_str(), -1, &f, PointF(0, 0), &fmt, &box);
			if (box.Width <= bw && box.Height <= bh * 1.05f)
				break;
		}
		Font f(&fam, em, FontStyleBold, UnitPixel);
		const RectF r(L, bandTop + line * 0.5f, R - L, B - bandTop - line);
		const float off = std::max(1.0f, std::round(S / 48.0f));
		SolidBrush shade(Color(90, 0, 0, 0));
		g.DrawString(label.c_str(), -1, &f, RectF(r.X, r.Y + off, r.Width, r.Height), &fmt, &shade);
		SolidBrush white(rgb(0xffffff));
		g.DrawString(label.c_str(), -1, &f, r, &fmt, &white);
	}

	BitmapData d{};
	Rect all(0, 0, S, S);
	bmp.LockBits(&all, ImageLockModeRead, PixelFormat32bppARGB, &d);
	out.resize(static_cast<size_t>(S) * S * 4);
	for (int y = 0; y < S; ++y)
	{
		const BYTE* row = static_cast<const BYTE*>(d.Scan0) + static_cast<ptrdiff_t>(y) * d.Stride;
		for (int x = 0; x < S; ++x)
		{
			BYTE* o = &out[(static_cast<size_t>(y) * S + x) * 4];
			o[0] = row[x * 4 + 2];
			o[1] = row[x * 4 + 1];
			o[2] = row[x * 4 + 0];
			o[3] = row[x * 4 + 3];
		}
	}
	bmp.UnlockBits(&d);
}

int wmain(int argc, wchar_t** argv)
{
	if (argc != 2)
	{
		fwprintf(stderr, L"usage: fileicons.exe <jobs file>\n");
		return 2;
	}
	GdiplusStartupInput in;
	ULONG_PTR token = 0;
	if (GdiplusStartup(&token, &in, nullptr) != Ok)
		return 3;
	std::wifstream jobs(argv[1]);
	std::wstring line;
	int n = 0;
	while (std::getline(jobs, line))
	{
		if (line.empty())
			continue;
		std::wstringstream ss(line);
		std::wstring outPath, size, label, hex, badge;
		std::getline(ss, outPath, L'\t');
		std::getline(ss, size, L'\t');
		std::getline(ss, label, L'\t');
		std::getline(ss, hex, L'\t');
		std::getline(ss, badge, L'\t');
		std::vector<BYTE> px;
		render(std::stoi(size), label, static_cast<unsigned>(std::stoul(hex, nullptr, 16)), badge, px);
		FILE* f = _wfopen(outPath.c_str(), L"wb");
		if (!f)
			return 4;
		fwrite(px.data(), 1, px.size(), f);
		fclose(f);
		++n;
	}
	GdiplusShutdown(token);
	wprintf(L"%d images\n", n);
	return 0;
}
