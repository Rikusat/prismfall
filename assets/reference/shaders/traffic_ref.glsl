// 参考シェーダ「Traffic」by @Xor（fragcoord.xyz / Ric 提供・2026-08-30）
// v50 新軌跡の移植元。UE 側は 2D リボン UV 空間へ移植（U=進行・V=幅・遠近項 per は移植しない）。
// 正典タスク: 【追加タスク】v50 — 流体オーラ+Traffic 軌跡

uniform vec2 u_resolution; //Pass resolution in pixels
#define NUM 9.0
#define SCROLL 0.3
#define SPEED 0.5
float ncos(float x)
{
    return cos(x)/(.5+.4*abs(cos(x)));
}
void main() {
  vec2 fragCoord = gl_FragCoord.xy;
    vec2 s = (fragCoord*2.0-u_resolution.xy) / u_resolution.y;
    float v = (s.y+1.0)*(s.y+1.0)*0.25;
    s.y -= 1.2;
    float per = 2.0/abs(s.y);
    vec3 col = vec3(0);
    for(float z=0.0; z<1.0; z+=0.1)
    {
        float d = 1.0+0.4*z;
        vec2 p = vec2(s.x*d,s.y+d)*per;
        vec2 s = p;
        s.y += SCROLL * u_time;
        vec2 c = s - 0.02*u_time + sin(s*4.1+.01*u_time);
        //s.x += 0.1*v*v*cos(sin(dot(round(c)+z,vec2(97,79)))*4e4);
        float shift = cos(z/.1);
        float wave = ncos(s.y)+ncos(s.y*0.6);
        s.x += shift+(wave)/(1.0+0.01*per*per);
        float w = s.x;
        float l = sin(s.y*.5+z/.1+SPEED*u_time*sign(shift));
        col += exp(min(l,-l/.3/(1.+4.*w*w)))*
        mix(vec3(1,.2,.2), vec3(1,1,.9), tanh(shift/.1)*.5+.5)
        / (abs(w) + 0.01*per) * per;
    }
    col = tanh(col/2e1);
    fragColor = vec4(col*col,1);
}
