// Animated main-menu backdrop. Drawn into a RenderTexture by MenuBackdrop (UI Toolkit element) in two passes:
// the picture with everything that moves in it, then the leaves, smoke and birds, a quad for each.
// _MotionMask (a pixel for every art pixel): R unused, G water flow, B cloth, A cloud drift.
// Trees do not move: a smooth warp of a flat picture made them wobble like jelly.
// Everything is a function of _BackTime: no state, the same time always gives the same frame.
// Positions are art pixels (origin top-left, y down); the picture has _ArtSize.z of its own pixels for each of them.
// The look is that of the game: flat paint, an uneven navy line around it.
Shader "Project2026/MenuBackdrop"
{
    Properties
    {
        _MainTex ("Background", 2D) = "white" {}
        _MotionMask ("Motion mask", 2D) = "black" {}

        // Set from MenuBackdropSettings. They are named here so that Unity knows they are colours and makes them linear.
        _Ink ("Ink", Color) = (0, 0, 0, 1)
        _GlintColor ("Glints", Color) = (1, 1, 1, 1)
        _LeafColorA ("Leaves", Color) = (0, 1, 0, 1)
        _LeafColorB ("Leaves, other", Color) = (1, 1, 0, 1)
        _SmokeColor ("Smoke", Color) = (1, 1, 1, 1)
        _SmokeShade ("Smoke, shade", Color) = (0.5, 0.5, 0.5, 1)
        _BirdColor ("Birds", Color) = (0, 0, 0, 1)
    }

    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Opaque" }

        ZWrite Off
        ZTest Always
        Cull Off

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

        #define TURN 6.2831853

        float4 _ArtSize;        // xy art size in pixels, z pixels of the picture for one of them
        float _BackTime;

        float Hash(float n) { return frac(sin(n * 12.9898) * 43758.5453); }
        float Hash2(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }

        // Art pixel (y down) -> texture uv (y up).
        float2 ToUv(float2 p) { return float2(p.x, _ArtSize.y - p.y) / _ArtSize.xy; }

        // How much of a pixel lies inside a shape. edge: distance to its edge in art pixels, negative inside.
        float Inside(float edge) { return saturate(0.5 - edge * _ArtSize.z); }
        ENDHLSL

        Pass
        {
            Name "Picture"

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag

            TEXTURE2D(_MainTex);
            SAMPLER(sampler_MainTex);
            TEXTURE2D(_MotionMask);
            SAMPLER(sampler_MotionMask);

            float4 _Water;          // x amplitude px, y speed
            float4 _Cloth;          // x amplitude px, y frames per s, z wave number per px, w frames per wave cycle
            float4 _Cloud;          // x amplitude px, y speed

            float4 _Glints;         // x rate (twinkles per cell per s), y strength, z cell size px
            float4 _GlintColor;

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

            float4 Mask(float2 p) { return SAMPLE_TEXTURE2D_LOD(_MotionMask, sampler_MotionMask, ToUv(p), 0); }

            float2 Displace(float2 p, float4 m, float t)
            {
                float2 o = 0;
                // Water: row-wise shimmer drifting along the stream.
                o.x += m.g * _Water.x * sin(p.y * 0.55 + p.x * 0.04 - t * _Water.y);
                // Clouds: a slow back-and-forth (the picture has no layers to scroll).
                o.x += m.a * _Cloud.x * sin(t * _Cloud.y + p.y * 0.01);
                // Cloth: a wave from the pole (0 there) to the free end, in drawn frames like the flags of the crest. Few
                // frames per cycle read as jitter, not as a wave.
                float frames = max(2.0, _Cloth.w);
                float frame = fmod(floor(t * _Cloth.y), frames);
                o.y += m.b * _Cloth.x * sin(frame * TURN / frames - p.x * _Cloth.z);
                return o;
            }

            // Sun on the water: one art pixel of each cell lights up for a moment, at its own phase.
            float3 Glints(float3 c, float2 p, float t)
            {
                float2 pp = floor(p) + 0.5;
                float cell = max(2.0, _Glints.z);
                float2 id = floor(pp / cell);
                // One pixel of the cell can glint, at its own phase.
                float2 spot = id * cell + floor(float2(Hash2(id + 7.1), Hash2(id + 3.7)) * cell) + 0.5;
                if (any(abs(pp - spot) > 0.5))
                    return c;

                float water = Mask(spot).g;
                float ph = frac(t * _Glints.x + Hash2(id));
                float on = smoothstep(0.0, 0.03, ph) * (1.0 - smoothstep(0.03, 0.08, ph));
                return c + _GlintColor.rgb * on * _Glints.y * step(0.55, water);
            }

            half4 Frag(Varyings input) : SV_Target
            {
                float t = _BackTime;
                float2 p = float2(input.uv.x, 1.0 - input.uv.y) * _ArtSize.xy;
                float4 m = Mask(p);
                float3 c = SAMPLE_TEXTURE2D_LOD(_MainTex, sampler_MainTex, ToUv(p + Displace(p, m, t)), 0).rgb;

                c = Glints(c, p, t);

                return half4(c, 1.0);
            }
            ENDHLSL
        }

        Pass
        {
            Name "Details"

            Blend One OneMinusSrcAlpha
            ColorMask RGB

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag

            // Quads in this order: the smoke of each chimney, leaves, birds. MenuBackdrop.cs draws all of them, the ones that
            // are not there now have no size.
            #define CHIMNEYS 2
            #define PUFFS 5
            #define LEAVES 16
            #define LEAF_AREAS 4
            #define BIRDS 4

            #define SMOKE 0.0
            #define LEAF 1.0
            #define BIRD 2.0

            float4 _Ink;

            float4 _Leaves;         // x count, y fall speed px/s, z sideways sway px, w fall distance px
            float4 _LeafAreas[LEAF_AREAS]; // x0 y0 x1 y1 where leaves start
            float4 _LeafColorA;
            float4 _LeafColorB;

            float4 _SmokeA;         // xy chimney top, z on (0/1)
            float4 _SmokeB;
            float4 _Smoke;          // x rise px/s, y height px, z puff radius px, w opacity
            float4 _SmokeColor;
            float4 _SmokeShade;

            float4 _Birds;          // x period s, y flight height px, z speed px/s, w on (0/1)
            float4 _BirdColor;

            struct Detail
            {
                float4 positionCS : SV_POSITION;
                float2 d : TEXCOORD0;                       // from the middle of the detail, art pixels
                nointerpolation float4 look : TEXCOORD1;    // x kind, y opacity; leaf: z angle, w how much of its face shows,
                                                            // -1..1; bird: z wings, -1 down..1 up; smoke: z chimney
                nointerpolation float4 more : TEXCOORD2;    // leaf: rgb colour; smoke: xy middle from the chimney top
            };

            static const float2 Corners[6] = { float2(-1, -1), float2(1, -1), float2(1, 1), float2(-1, -1), float2(1, 1), float2(-1, 1) };
            static const float2 BirdOffsets[BIRDS] = { float2(0, 0), float2(-13, 6), float2(-24, -5), float2(-36, 8) };

            // ---- where the details are: each sets its middle and how far it reaches ----

            void PlaceSmoke(uint i, inout Detail o, inout float2 at, inout float reach)
            {
                float4 top = i == 0 ? _SmokeA : _SmokeB;
                if (top.z < 0.5)
                    return;

                float2 middle = float2(_Smoke.z, -0.5 * _Smoke.y);
                at = top.xy + middle;
                reach = 0.5 * _Smoke.y + 1.5 * _Smoke.z;
                o.look = float4(SMOKE, _Smoke.w, i, 0);
                o.more = float4(middle, 0, 0);
            }

            void PlaceLeaf(uint i, float t, inout Detail o, inout float2 at, inout float reach)
            {
                if (i >= (uint)_Leaves.x)
                    return;

                float fallTime = _Leaves.w / max(1.0, _Leaves.y);
                float period = fallTime * 1.8;
                float h = Hash(i + 1.3);
                float cycle = floor((t + h * period) / period);
                float lt = (t + h * period) - cycle * period;
                if (lt > fallTime)
                    return;

                // Each fall starts from another random point of one of the areas.
                float4 area = _LeafAreas[i % LEAF_AREAS];
                float hc = Hash(i * 17.0 + cycle * 3.1);
                float2 start = float2(lerp(area.x, area.z, hc), lerp(area.y, area.w, Hash(hc * 91.0)));
                at = start + float2(_Leaves.z * sin(lt * 1.7 + h * 6.3) + lt * 3.0, lt * _Leaves.y);
                reach = 4.2;
                // It shows up and goes softly, spins slowly, rocks with the sway and turns over.
                float side = hc > 0.5 ? 1.0 : -1.0;
                o.look = float4(LEAF, smoothstep(0.0, 0.4, lt) * (1.0 - smoothstep(0.75, 1.0, lt / fallTime)),
                                hc * TURN + side * lt * 1.1 + 0.7 * cos(lt * 1.7 + h * 6.3), cos(lt * 2.6 + h * 9.0));
                o.more = h > 0.5 ? _LeafColorA : _LeafColorB;
            }

            void PlaceBird(uint i, float t, inout Detail o, inout float2 at, inout float reach)
            {
                float flight = (_ArtSize.x + 160.0) / max(1.0, _Birds.z);
                float flock = floor(t / max(flight, _Birds.x));
                float lt = t - flock * max(flight, _Birds.x);
                if (_Birds.w < 0.5 || lt > flight)
                    return;

                // Every pass flies at a slightly different height.
                float2 lead = float2(-80.0 + lt * _Birds.z, _Birds.y + (Hash(flock) - 0.5) * 50.0 + sin(lt * 0.6) * 5.0);
                at = lead + BirdOffsets[i] + float2(0, sin(lt * 2.0 + i) * 1.5);
                reach = 6.0;
                o.look = float4(BIRD, 1.0, sin((lt * 2.5 + i * 0.27) * TURN), 0);
            }

            Detail Vert(uint id : SV_VertexID)
            {
                Detail o = (Detail)0;
                float2 at = 0;
                float reach = 0;
                uint i = id / 6;

                if (i < CHIMNEYS)
                    PlaceSmoke(i, o, at, reach);
                else if (i < CHIMNEYS + LEAVES)
                    PlaceLeaf(i - CHIMNEYS, _BackTime, o, at, reach);
                else
                    PlaceBird(i - CHIMNEYS - LEAVES, _BackTime, o, at, reach);

                o.d = Corners[id % 6] * reach;
                float2 clip = ToUv(at + o.d) * 2.0 - 1.0;
                #if UNITY_UV_STARTS_AT_TOP
                clip.y = -clip.y;
                #endif
                o.positionCS = float4(clip, 0.0, 1.0);
                return o;
            }

            // ---- what they look like ----

            // Flat paint with a line of ink along the inside of its edge, premultiplied.
            float4 Drawn(float edge, float ink, float3 paint)
            {
                return float4(lerp(_Ink.rgb, paint, Inside(edge + ink)), 1.0) * Inside(edge);
            }

            // Puffs like the dust of the game, each two uneven balls, light from above left. They come out of the chimney, grow
            // together, get small at the top and are gone. d: from the chimney top.
            float4 DrawSmoke(float2 d, float chimney)
            {
                const float2 Light = float2(-0.25, -0.43);
                const float Melt = 1.2;
                float life = _Smoke.y / max(0.5, _Smoke.x);
                float edge = 1e3, nearest = 1e3, shade = 0.0, size = 1.0;

                [unroll]
                for (int k = 0; k < PUFFS; k++)
                {
                    float turn = _BackTime / life + k / (float)PUFFS;
                    float u = frac(turn);
                    float lt = u * life;
                    float h = Hash(floor(turn) * 7.3 + k * 3.1 + chimney * 5.7);
                    float r = _Smoke.z * lerp(0.6, 1.0, sqrt(u)) * lerp(0.88, 1.12, h) * smoothstep(0.0, 0.1, u) * (1.0 - smoothstep(0.55, 1.0, u));
                    if (r < 0.3)
                        continue;

                    float2 at = float2(sin(lt * 1.3 + k * 2.1) * 2.0 + lt * 1.5, -lt * _Smoke.x);
                    float2 way;
                    sincos(h * TURN + lt * (h > 0.5 ? 0.4 : -0.4), way.y, way.x);

                    [unroll]
                    for (int j = 0; j < 2; j++)
                    {
                        float ball = j == 0 ? r : r * 0.7;
                        float2 e = d - at - (j == 0 ? 0.0 : way * float2(0.85, 0.6) * r);
                        float a = atan2(e.y, e.x);
                        float gap = length(e) - ball * (1.0 + 0.05 * sin(2.0 * a + h * 9.0 + j) + 0.03 * sin(3.0 * a - h * 6.0));

                        if (gap < nearest)
                        {
                            nearest = gap;
                            size = ball;
                            shade = length(e - Light * ball) / ball;
                        }

                        // Neighbours melt into each other.
                        float both = saturate(0.5 + 0.5 * (edge - gap) / Melt);
                        edge = lerp(edge, gap, both) - Melt * both * (1.0 - both);
                    }
                }

                float3 paint = lerp(_SmokeShade.rgb, _SmokeColor.rgb, 0.5 * (Inside((shade - 0.87) * size) + Inside((shade - 1.14) * size)));
                return Drawn(edge, min(0.8, size * 0.35), paint) * Inside(d.y - 1.0);   // what is lower is still in the chimney
            }

            // A leaf from stem (left) to tip: two bows, a light and a dark half. face: it gets narrow as it turns over.
            float4 DrawLeaf(float2 d, float angle, float face, float3 color)
            {
                const float Reach = 2.5;
                const float Outline = 0.6;
                float2 way;
                sincos(angle, way.y, way.x);
                d = float2(dot(d, way), dot(d, float2(-way.y, way.x)));

                float x = d.x / Reach;
                float wide = 1.55 * max(abs(face), 0.3);
                float bow = wide * (1.0 - x * x) * (1.0 - 0.35 * x);
                float slope = wide / Reach * (-2.0 * x * (1.0 - 0.35 * x) - 0.35 * (1.0 - x * x));
                float blade = (abs(d.y) - bow) / sqrt(1.0 + slope * slope);
                float stem = length(float2(max(abs(d.x + Reach + 0.5) - 0.7, 0.0), d.y)) - 0.35;

                float3 paint = color * lerp(0.72, 1.12, Inside(face > 0.0 ? d.y : -d.y));
                float4 leaf = Drawn(blade - Outline, Outline, paint);
                return leaf + float4(_Ink.rgb, 1.0) * Inside(stem) * (1.0 - leaf.a);
            }

            // Two strokes of a brush, one for each wing: an arch that swings up and down, thin at its end.
            float4 DrawBird(float2 d, float wings)
            {
                float span = 4.6 - 0.6 * abs(wings);
                float x = abs(d.x) / span;
                float s = min(x, 1.0);
                float y = -1.2 * sin(s * 2.7) - 1.9 * wings * s * sqrt(s);
                float slope = (-3.24 * cos(s * 2.7) - 2.85 * wings * sqrt(s)) / span;
                float edge = abs(d.y - y) / sqrt(1.0 + slope * slope) - lerp(0.8, 0.28, s);
                return float4(_BirdColor.rgb, 1.0) * Inside(max(edge, (x - 1.0) * span));
            }

            half4 Frag(Detail i) : SV_Target
            {
                float4 c;

                [branch]
                if (i.look.x == SMOKE)
                    c = DrawSmoke(i.d + i.more.xy, i.look.z);
                else if (i.look.x == LEAF)
                    c = DrawLeaf(i.d, i.look.z, i.look.w, i.more.rgb);
                else
                    c = DrawBird(i.d, i.look.z);

                return half4(c * i.look.y);
            }
            ENDHLSL
        }
    }
}
