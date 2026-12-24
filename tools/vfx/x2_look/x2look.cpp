// RI1 段 1d: VFX の材の式を UE なしで描く下見の道具（D3D11・画面なし）。呼ぶ側 = tools/vfx/x2_look.py（材の式 x2_shaders.py・網 x2_meshes.py をそのまま渡す）。
//   作り方 = x2_look.py が自分で cl を呼ぶ（置き場 C:/xgear_tools/vfx_x2/look/x2look.exe）。git に入れるのはこの元だけ。
//   読む台本（1 行 1 命令）:
//     size W H                     … 描く大きさ（縮めるのは Python の側）
//     tex 名 生の RGBA8 の道 w h mips
//     mesh 名 道                   … u32 頂点数・u32 索引数・float × 18 × 頂点数・u32 × 索引数
//     shader 名 道.hlsl            … VSMain / PSMain。cbuffer b0 = float4 c[48]
//     frame 出す道 r g b           … 新しい 1 枚（背景の色）
//     draw 網 材 cull(0 なし 1 裏 2 表) blend(0 不透明 1 半透明 2 足し算) テクスチャ数 名… 数 192 個
//     end
#define NOMINMAX
#include <windows.h>
#include <d3d11.h>
#include <d3dcompiler.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <map>
#include <sstream>
#include <string>
#include <vector>
#pragma comment(lib, "d3d11.lib")
#pragma comment(lib, "d3dcompiler.lib")

static ID3D11Device* D; static ID3D11DeviceContext* C;
struct M { ID3D11Buffer* vb; ID3D11Buffer* ib; UINT n; };
struct S { ID3D11VertexShader* vs; ID3D11PixelShader* ps; ID3D11InputLayout* il; };
#define CK(x) do { HRESULT h_ = (x); if (FAILED(h_)) { printf("NG %s : %08lx (line %d)\n", #x, (unsigned long)h_, __LINE__); exit(3); } } while (0)

static std::vector<char> ReadAll(const std::string& p)
{
	std::ifstream f(p, std::ios::binary);
	if (!f) { printf("NG open %s\n", p.c_str()); exit(4); }
	return std::vector<char>((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
}

static ID3DBlob* Comp(const std::vector<char>& src, const char* ent, const char* tgt, const std::string& nm)
{
	ID3DBlob* b = nullptr; ID3DBlob* e = nullptr;
	HRESULT h = D3DCompile(src.data(), src.size(), nm.c_str(), nullptr, nullptr, ent, tgt, D3DCOMPILE_OPTIMIZATION_LEVEL1, 0, &b, &e);
	if (FAILED(h)) { printf("NG compile %s %s\n%s\n", nm.c_str(), ent, e ? (const char*)e->GetBufferPointer() : ""); exit(5); }
	return b;
}

int main(int argc, char** argv)
{
	if (argc < 2) { return 1; }
	D3D_FEATURE_LEVEL fl;
	CK(D3D11CreateDevice(nullptr, D3D_DRIVER_TYPE_HARDWARE, nullptr, 0, nullptr, 0, D3D11_SDK_VERSION, &D, &fl, &C));
	std::map<std::string, M> meshes; std::map<std::string, S> shaders; std::map<std::string, ID3D11ShaderResourceView*> texs;
	UINT W = 1280, H = 720;
	ID3D11Texture2D* rt = nullptr; ID3D11RenderTargetView* rtv = nullptr; ID3D11Texture2D* dl = nullptr; ID3D11RenderTargetView* dlv = nullptr; ID3D11ShaderResourceView* dls = nullptr;
	ID3D11Texture2D* ds = nullptr; ID3D11DepthStencilView* dsv = nullptr; ID3D11Texture2D* st = nullptr;
	ID3D11Buffer* cb = nullptr;
	{ D3D11_BUFFER_DESC b = {}; b.ByteWidth = 48 * 16; b.Usage = D3D11_USAGE_DEFAULT; b.BindFlags = D3D11_BIND_CONSTANT_BUFFER; CK(D->CreateBuffer(&b, nullptr, &cb)); }
	ID3D11SamplerState* sm = nullptr;
	{ D3D11_SAMPLER_DESC s = {}; s.Filter = getenv("X2LOOK_LINEAR") ? D3D11_FILTER_MIN_MAG_LINEAR_MIP_POINT : D3D11_FILTER_ANISOTROPIC; s.MaxAnisotropy = 8; s.AddressU = s.AddressV = s.AddressW = D3D11_TEXTURE_ADDRESS_WRAP; s.MaxLOD = 100; s.ComparisonFunc = D3D11_COMPARISON_NEVER; CK(D->CreateSamplerState(&s, &sm)); }
	ID3D11RasterizerState* rs[3];
	for (int i = 0; i < 3; ++i) { D3D11_RASTERIZER_DESC r = {}; r.FillMode = D3D11_FILL_SOLID; r.CullMode = i == 0 ? D3D11_CULL_NONE : (i == 1 ? D3D11_CULL_BACK : D3D11_CULL_FRONT); r.DepthClipEnable = TRUE; CK(D->CreateRasterizerState(&r, &rs[i])); }
	ID3D11BlendState* bs[3];
	for (int i = 0; i < 3; ++i)
	{
		D3D11_BLEND_DESC b = {}; auto& t = b.RenderTarget[0]; t.RenderTargetWriteMask = 15; t.BlendEnable = i != 0; t.SrcBlend = D3D11_BLEND_SRC_ALPHA; t.DestBlend = i == 2 ? D3D11_BLEND_ONE : D3D11_BLEND_INV_SRC_ALPHA;
		t.BlendOp = D3D11_BLEND_OP_ADD; t.SrcBlendAlpha = D3D11_BLEND_ONE; t.DestBlendAlpha = D3D11_BLEND_INV_SRC_ALPHA; t.BlendOpAlpha = D3D11_BLEND_OP_ADD; CK(D->CreateBlendState(&b, &bs[i]));
	}
	ID3D11DepthStencilState* dss[3];   // 2 = 奥行きの検査なし（光の塊 = 床に切られない）
	for (int i = 0; i < 3; ++i) { D3D11_DEPTH_STENCIL_DESC d = {}; d.DepthEnable = i < 2 ? TRUE : FALSE; d.DepthWriteMask = i == 0 ? D3D11_DEPTH_WRITE_MASK_ALL : D3D11_DEPTH_WRITE_MASK_ZERO; d.DepthFunc = D3D11_COMPARISON_LESS_EQUAL; CK(D->CreateDepthStencilState(&d, &dss[i])); }

	std::ifstream in(argv[1]); std::string line, outp; bool open = false;
	auto Flush = [&]()
	{
		if (!open) { return; }
		C->CopyResource(st, rt);
		D3D11_MAPPED_SUBRESOURCE m; CK(C->Map(st, 0, D3D11_MAP_READ, 0, &m));
		FILE* f = fopen(outp.c_str(), "wb"); if (!f) { printf("NG out %s\n", outp.c_str()); exit(6); }
		for (UINT y = 0; y < H; ++y) { fwrite((const char*)m.pData + size_t(y) * m.RowPitch, 1, size_t(W) * 8, f); }
		fclose(f); C->Unmap(st, 0); open = false;
	};
	while (std::getline(in, line))
	{
		std::istringstream is(line); std::string op; is >> op;
		if (op == "size")
		{
			is >> W >> H;
			D3D11_TEXTURE2D_DESC t = {}; t.Width = W; t.Height = H; t.MipLevels = 1; t.ArraySize = 1; t.SampleDesc.Count = 1; t.Format = DXGI_FORMAT_R16G16B16A16_FLOAT; t.BindFlags = D3D11_BIND_RENDER_TARGET;
			CK(D->CreateTexture2D(&t, nullptr, &rt)); CK(D->CreateRenderTargetView(rt, nullptr, &rtv));
			D3D11_TEXTURE2D_DESC s = t; s.BindFlags = 0; s.Usage = D3D11_USAGE_STAGING; s.CPUAccessFlags = D3D11_CPU_ACCESS_READ; CK(D->CreateTexture2D(&s, nullptr, &st));
			t.Format = DXGI_FORMAT_R32_FLOAT; t.BindFlags = D3D11_BIND_RENDER_TARGET | D3D11_BIND_SHADER_RESOURCE; CK(D->CreateTexture2D(&t, nullptr, &dl)); CK(D->CreateRenderTargetView(dl, nullptr, &dlv)); CK(D->CreateShaderResourceView(dl, nullptr, &dls));
			t.Format = DXGI_FORMAT_D32_FLOAT; t.BindFlags = D3D11_BIND_DEPTH_STENCIL; CK(D->CreateTexture2D(&t, nullptr, &ds)); CK(D->CreateDepthStencilView(ds, nullptr, &dsv));
		}
		else if (op == "tex")
		{
			std::string nm, p; UINT w, h, mips; is >> nm >> p >> w >> h >> mips;
			std::vector<char> raw = ReadAll(p);
			std::vector<D3D11_SUBRESOURCE_DATA> sd(mips); size_t o = 0; UINT ww = w, hh = h;
			for (UINT i = 0; i < mips; ++i) { sd[i].pSysMem = raw.data() + o; sd[i].SysMemPitch = ww * 4; o += size_t(ww) * hh * 4; ww = ww > 1 ? ww / 2 : 1; hh = hh > 1 ? hh / 2 : 1; }
			if (o > raw.size()) { printf("NG tex %s size\n", nm.c_str()); return 7; }
			D3D11_TEXTURE2D_DESC t = {}; t.Width = w; t.Height = h; t.MipLevels = mips; t.ArraySize = 1; t.SampleDesc.Count = 1; t.Format = DXGI_FORMAT_R8G8B8A8_UNORM; t.BindFlags = D3D11_BIND_SHADER_RESOURCE; t.Usage = D3D11_USAGE_IMMUTABLE;
			ID3D11Texture2D* x; CK(D->CreateTexture2D(&t, sd.data(), &x)); ID3D11ShaderResourceView* v; CK(D->CreateShaderResourceView(x, nullptr, &v)); texs[nm] = v;
		}
		else if (op == "mesh")
		{
			std::string nm, p; is >> nm >> p; std::vector<char> raw = ReadAll(p);
			UINT nv, ni; memcpy(&nv, raw.data(), 4); memcpy(&ni, raw.data() + 4, 4);
			D3D11_BUFFER_DESC b = {}; b.Usage = D3D11_USAGE_IMMUTABLE; b.ByteWidth = nv * 72; b.BindFlags = D3D11_BIND_VERTEX_BUFFER; D3D11_SUBRESOURCE_DATA sd = {}; sd.pSysMem = raw.data() + 8;
			M m; m.n = ni; CK(D->CreateBuffer(&b, &sd, &m.vb)); b.ByteWidth = ni * 4; b.BindFlags = D3D11_BIND_INDEX_BUFFER; sd.pSysMem = raw.data() + 8 + size_t(nv) * 72; CK(D->CreateBuffer(&b, &sd, &m.ib)); meshes[nm] = m;
		}
		else if (op == "shader")
		{
			std::string nm, p; is >> nm >> p; std::vector<char> src = ReadAll(p);
			ID3DBlob* vb = Comp(src, "VSMain", "vs_5_0", nm); ID3DBlob* pb = Comp(src, "PSMain", "ps_5_0", nm);
			S s; CK(D->CreateVertexShader(vb->GetBufferPointer(), vb->GetBufferSize(), nullptr, &s.vs)); CK(D->CreatePixelShader(pb->GetBufferPointer(), pb->GetBufferSize(), nullptr, &s.ps));
			D3D11_INPUT_ELEMENT_DESC e[] = {
				{ "POSITION", 0, DXGI_FORMAT_R32G32B32_FLOAT, 0, 0, D3D11_INPUT_PER_VERTEX_DATA, 0 }, { "NORMAL", 0, DXGI_FORMAT_R32G32B32_FLOAT, 0, 12, D3D11_INPUT_PER_VERTEX_DATA, 0 },
				{ "TEXCOORD", 0, DXGI_FORMAT_R32G32_FLOAT, 0, 24, D3D11_INPUT_PER_VERTEX_DATA, 0 }, { "TEXCOORD", 1, DXGI_FORMAT_R32G32_FLOAT, 0, 32, D3D11_INPUT_PER_VERTEX_DATA, 0 },
				{ "TEXCOORD", 2, DXGI_FORMAT_R32G32_FLOAT, 0, 40, D3D11_INPUT_PER_VERTEX_DATA, 0 }, { "TEXCOORD", 3, DXGI_FORMAT_R32G32_FLOAT, 0, 48, D3D11_INPUT_PER_VERTEX_DATA, 0 },
				{ "COLOR", 0, DXGI_FORMAT_R32G32B32A32_FLOAT, 0, 56, D3D11_INPUT_PER_VERTEX_DATA, 0 } };
			CK(D->CreateInputLayout(e, 7, vb->GetBufferPointer(), vb->GetBufferSize(), &s.il)); shaders[nm] = s;
		}
		else if (op == "frame")
		{
			Flush(); float c[4] = { 0, 0, 0, 0 }; is >> outp >> c[0] >> c[1] >> c[2]; open = true;
			ID3D11ShaderResourceView* nul[8] = {}; C->PSSetShaderResources(0, 8, nul);
			float far_[4] = { 1e7f, 0, 0, 0 }; C->ClearRenderTargetView(rtv, c); C->ClearRenderTargetView(dlv, far_); C->ClearDepthStencilView(dsv, D3D11_CLEAR_DEPTH, 1.f, 0);
			D3D11_VIEWPORT vp = { 0, 0, float(W), float(H), 0, 1 }; C->RSSetViewports(1, &vp); C->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
			C->VSSetConstantBuffers(0, 1, &cb); C->PSSetConstantBuffers(0, 1, &cb); C->PSSetSamplers(0, 1, &sm); C->VSSetSamplers(0, 1, &sm);
		}
		else if (op == "draw")
		{
			std::string mn, sn; int cull, blend, nt; is >> mn >> sn >> cull >> blend >> nt; const bool nodepth = cull >= 10; cull %= 10;
			std::vector<std::string> tn(nt); for (auto& x : tn) { is >> x; }
			float c[192] = {}; for (int i = 0; i < 192; ++i) { if (!(is >> c[i])) { break; } }
			if (!meshes.count(mn) || !shaders.count(sn)) { printf("NG draw %s %s\n", mn.c_str(), sn.c_str()); return 8; }
			C->UpdateSubresource(cb, 0, nullptr, c, 0, 0);
			ID3D11ShaderResourceView* nul[8] = {}; C->PSSetShaderResources(0, 8, nul);
			if (blend == 0) { ID3D11RenderTargetView* r[2] = { rtv, dlv }; C->OMSetRenderTargets(2, r, dsv); }
			else { C->OMSetRenderTargets(1, &rtv, dsv); C->PSSetShaderResources(7, 1, &dls); }
			for (int i = 0; i < nt; ++i) { if (!texs.count(tn[i])) { printf("NG tex %s\n", tn[i].c_str()); return 9; } C->PSSetShaderResources(i, 1, &texs[tn[i]]); }
			C->RSSetState(rs[cull]); C->OMSetBlendState(bs[blend], nullptr, 0xffffffff); C->OMSetDepthStencilState(dss[nodepth ? 2 : (blend == 0 ? 0 : 1)], 0);
			const M& m = meshes[mn]; const S& s = shaders[sn]; UINT stride = 72, off = 0;
			C->IASetInputLayout(s.il); C->IASetVertexBuffers(0, 1, &m.vb, &stride, &off); C->IASetIndexBuffer(m.ib, DXGI_FORMAT_R32_UINT, 0); C->VSSetShader(s.vs, nullptr, 0); C->PSSetShader(s.ps, nullptr, 0);
			C->DrawIndexed(m.n, 0, 0);
			if (const char* tv = getenv("X2LOOK_TIME"))   // 重さ: 同じ描き方を N 回くり返して GPU の時刻を取る（不透明 = 奥行きが等しい画素だけ塗る = ゲームの土台の段と同じ数え方）
			{
				const int N = atoi(tv) > 0 ? atoi(tv) : 1; static ID3D11Query* q[3] = { nullptr, nullptr, nullptr };
				if (!q[0]) { D3D11_QUERY_DESC d = {}; d.Query = D3D11_QUERY_TIMESTAMP_DISJOINT; CK(D->CreateQuery(&d, &q[0])); d.Query = D3D11_QUERY_TIMESTAMP; CK(D->CreateQuery(&d, &q[1])); CK(D->CreateQuery(&d, &q[2])); }
				double best = 1e9;   // 6 回に分けて測り、いちばん短い回を取る（GPU の速さの上がり下がりを拾わない）
				for (int w = 0; w < 6; ++w)
				{
					for (int k = 0; k < 4; ++k) { C->DrawIndexed(m.n, 0, 0); }
					C->Begin(q[0]); C->End(q[1]); for (int k = 0; k < N; ++k) { C->DrawIndexed(m.n, 0, 0); } C->End(q[2]); C->End(q[0]); C->Flush();
					D3D11_QUERY_DATA_TIMESTAMP_DISJOINT dj; UINT64 t0 = 0, t1 = 0; while (C->GetData(q[0], &dj, sizeof(dj), 0) != S_OK) { Sleep(1); } while (C->GetData(q[1], &t0, 8, 0) != S_OK) { Sleep(1); } while (C->GetData(q[2], &t1, 8, 0) != S_OK) { Sleep(1); }
					if (!dj.Disjoint) { const double v = double(t1 - t0) * 1000.0 / double(dj.Frequency) / N; if (v < best) { best = v; } }
				}
				printf("T %s %s %.4f\n", sn.c_str(), mn.c_str(), best);
			}
		}
		else if (op == "end") { Flush(); break; }
	}
	Flush();
	printf("OK\n");
	return 0;
}
