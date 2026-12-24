// Animated main-menu backdrop. Blitted into a RenderTexture by MenuBackdrop (UI Toolkit element).
// _MotionMask (same size as the art): R unused, G water flow, B cloth, A cloud drift.
// Trees do not move: a smooth warp of a flat picture made them wobble like jelly. Cloth moves in sharp pixel-art frames.
// Everything is a function of _BackTime: no state, the same time always gives the same frame.
// Positions are art pixels (origin top-left, y down); particles snap to whole art pixels to match the pixel art.
Shader "Project2026/MenuBackdrop"
{
    Properties
    {
        _MainTex ("Background", 2D) = "white" {}
        _MotionMask ("Motion mask", 2D) = "black" {}
    }

    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Opaque" }

        ZWrite Off
        ZTest Always
        Cull Off

        Pass
        {
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            #define MAX_LEAVES 16
            #define MAX_LEAF_AREAS 4
            #define SMOKE_PUFFS 5
            #define BIRDS 4

            TEXTURE2D(_MainTex);
            SAMPLER(sampler_MainTex);
            TEXTURE2D(_MotionMask);
            SAMPLER(sampler_MotionMask);

            float4 _ArtSize;        // xy art size in pixels
            float _BackTime;

            float4 _Water;          // x amplitude px, y speed
            float4 _Cloth;          // x amplitude px (whole steps), y frames per s, z wave number per px, w frames per wave cycle
            float4 _Cloud;          // x amplitude px, y speed

            float4 _Glints;         // x rate (twinkles per cell per s), y strength, z cell size px
            float4 _GlintColor;

            float4 _Leaves;         // x count, y fall speed px/s, z sideways sway px, w fall distance px
            float4 _LeafAreas[MAX_LEAF_AREAS]; // x0 y0 x1 y1 where leaves start
            float4 _LeafColorA;
            float4 _LeafColorB;

            float4 _SmokeA;         // xy chimney top, z on (0/1)
            float4 _SmokeB;
            float4 _Smoke;          // x rise px/s, y height px, z puff radius px, w opacity
            float4 _SmokeColor;

            float4 _Birds;          // x period s, y flight height px, z speed px/s, w on (0/1)
            float4 _BirdColor;

            struct Attributes
            {
                float4 positionOS : POSITION;
                float2 uv : TEXCOORD0;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
            };

            Varyings Vert(Attributes input)
            {
                Varyings output;
                output.positionCS = TransformObjectToHClip(input.positionOS.xyz);
                output.uv = input.uv;
                return output;
            }

            static const float2 BirdOffsets[BIRDS] = { float2(0, 0), float2(-13, 6), float2(-24, -5), float2(-36, 8) };

            float Hash(float n) { return frac(sin(n * 12.9898) * 43758.5453); }
            float Hash2(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }

            // Art pixel (y down) -> texture uv (y up).
            float2 ToUv(float2 p) { return float2(p.x, _ArtSize.y - p.y) / _ArtSize.xy; }

            float4 Mask(float2 p) { return SAMPLE_TEXTURE2D_LOD(_MotionMask, sampler_MotionMask, ToUv(p), 0); }

            float2 Displace(float2 p, float4 m, float t)
            {
                float2 o = 0;
                // Water: row-wise shimmer drifting along the stream.
                o.x += m.g * _Water.x * sin(p.y * 0.55 + p.x * 0.04 - t * _Water.y);
                // Clouds: a slow back-and-forth (the picture has no layers to scroll).
                o.x += m.a * _Cloud.x * sin(t * _Cloud.y + p.y * 0.01);
                return o;
            }

            // Cloth: _Cloth.w frames per cycle, each column of the cloth shifted by whole pixels (0 at the pole, more toward
            // the free end). The wave runs from the pole to the free end; few frames per cycle read as jitter, not as a wave.
            float ClothStep(float2 pp, float cloth, float t)
            {
                float frames = max(2.0, _Cloth.w);
                float frame = fmod(floor(t * _Cloth.y), frames);
                return round(cloth * _Cloth.x * sin(frame * 6.2831853 / frames - pp.x * _Cloth.z));
            }

            void Over(inout float3 c, float4 s, float a) { c = lerp(c, s.rgb, saturate(s.a * a)); }

            float3 Glints(float3 c, float2 pp, float t)
            {
                float cell = max(2.0, _Glints.z);
                float2 id = floor(pp / cell);
                float h = Hash2(id);
                // One pixel of the cell can glint, at its own phase.
                float2 spot = id * cell + floor(float2(Hash2(id + 7.1), Hash2(id + 3.7)) * cell) + 0.5;
                if (any(abs(pp - spot) > 0.5))
                    return c;

                float water = Mask(spot).g;
                float ph = frac(t * _Glints.x + h);
                float on = smoothstep(0.0, 0.03, ph) * (1.0 - smoothstep(0.03, 0.08, ph));
                return c + _GlintColor.rgb * on * _Glints.y * step(0.55, water);
            }

            void Leaves(inout float3 c, float2 pp, float t)
            {
                float fallTime = _Leaves.w / max(1.0, _Leaves.y);
                float period = fallTime * 1.8;

                [unroll]
                for (int i = 0; i < MAX_LEAVES; i++)
                {
                    if (i >= (int)_Leaves.x)
                        break;

                    float h = Hash(i + 1.3);
                    float cycle = floor((t + h * period) / period);
                    float lt = (t + h * period) - cycle * period;
                    if (lt > fallTime)
                        continue;

                    // Each fall starts from another random point of one of the areas.
                    float4 area = _LeafAreas[i % MAX_LEAF_AREAS];
                    float hc = Hash(i * 17.0 + cycle * 3.1);
                    float2 start = float2(lerp(area.x, area.z, hc), lerp(area.y, area.w, Hash(hc * 91.0)));
                    float2 pos = start + float2(_Leaves.z * sin(lt * 1.7 + h * 6.3) + lt * 3.0, lt * _Leaves.y);
                    float2 d = pp - (floor(pos) + 0.5);
                    // 2x1 leaf that flips to 1x2 as it tumbles.
                    bool flip = frac(lt * 0.9 + h) > 0.5;
                    float2 size = flip ? float2(0.5, 1.5) : float2(1.5, 0.5);
                    if (d.x < -0.5 || d.y < -0.5 || d.x > size.x || d.y > size.y)
                        continue;

                    float fade = 1.0 - smoothstep(0.75, 1.0, lt / fallTime);
                    Over(c, h > 0.5 ? _LeafColorA : _LeafColorB, fade);
                }
            }

            void Smoke(inout float3 c, float2 pp, float t, float4 src)
            {
                if (src.z < 0.5)
                    return;

                float life = _Smoke.y / max(0.5, _Smoke.x);

                [unroll]
                for (int k = 0; k < SMOKE_PUFFS; k++)
                {
                    float lt = frac(t / life + k / (float)SMOKE_PUFFS) * life;
                    float u = lt / life;
                    float2 pos = src.xy + float2(sin(lt * 1.3 + k * 2.1) * 2.0 + lt * 1.5, -lt * _Smoke.x);
                    float r = lerp(1.0, _Smoke.z, sqrt(u));
                    float2 d = pp - (floor(pos) + 0.5);
                    if (dot(d, d) > r * r)
                        continue;

                    float a = smoothstep(0.0, 0.12, u) * (1.0 - smoothstep(0.55, 1.0, u)) * _Smoke.w;
                    Over(c, _SmokeColor, a);
                }
            }

            void Birds(inout float3 c, float2 pp, float t)
            {
                if (_Birds.w < 0.5)
                    return;

                float flight = (_ArtSize.x + 160.0) / max(1.0, _Birds.z);
                float flock = floor(t / max(flight, _Birds.x));
                float lt = t - flock * max(flight, _Birds.x);
                if (lt > flight)
                    return;

                // Every pass flies at a slightly different height.
                float2 lead = float2(-80.0 + lt * _Birds.z, _Birds.y + (Hash(flock) - 0.5) * 50.0 + sin(lt * 0.6) * 5.0);
                [unroll]
                for (int i = 0; i < BIRDS; i++)
                {
                    float2 d = floor(pp) - floor(lead + BirdOffsets[i] +float2(0, sin(lt * 2.0 + i) * 1.5));
                    float ax = abs(d.x);
                    if (ax > 2.0)
                        continue;

                    // Two frames: wings up (v) and wings down (^).
                    bool up = frac(lt * 2.5 + i * 0.27) < 0.5;
                    float wing = ax >= 2.0 ? 1.0 : 0.0;
                    if (d.y == (up ? -wing : wing) || (ax == 0.0 && d.y == 0.0))
                        Over(c, _BirdColor, 1.0);
                }
            }

            half4 Frag(Varyings input) : SV_Target
            {
                float t = _BackTime;
                float2 p = float2(input.uv.x, 1.0 - input.uv.y) * _ArtSize.xy;
                float2 pp = floor(p) + 0.5;

                float4 m = Mask(p);
                float2 q = p + Displace(p, m, t);
                float3 c = SAMPLE_TEXTURE2D_LOD(_MainTex, sampler_MainTex, ToUv(q), 0).rgb;

                // Cloth pixels take the texel a whole step above/below: a texel-center sample, no blending.
                float shift = ClothStep(pp, m.b, t);
                if (shift != 0.0)
                    c = SAMPLE_TEXTURE2D_LOD(_MainTex, sampler_MainTex, ToUv(pp + float2(0.0, shift)), 0).rgb;

                c = Glints(c, pp, t);
                Smoke(c, pp, t, _SmokeA);
                Smoke(c, pp, t, _SmokeB);
                Leaves(c, pp, t);
                Birds(c, pp, t);

                return half4(c, 1.0);
            }
            ENDHLSL
        }
    }
}
