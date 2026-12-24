// Vertex-colored rounded quads (HP bars). Used by BatchedQuadMesh: the whole layer is one draw call.
// Every quad is drawn as an antialiased pill (radius = half its height) from TEXCOORD1: local position from the quad
// center (xy) and half size (zw). A negative w marks a fill quad: it gets the look of the HUD wave bar fill,
// a light stripe along the top and a slightly darker bottom. The frame quad stays flat.
// At night a bar is hidden while its unit stands in the dark, so it does not give away an unlit enemy.
// The uv of every vertex of a bar is the world position of its unit: the light map is read there, in the
// vertex shader, so the bar is shown or hidden as a whole and never half transparent (no texture read per pixel).
Shader "Project2026/OverlayColor"
{
    Properties
    {
        _Highlight ("Top highlight (to white)", Range(0, 1)) = 0.4
        _HighlightHeight ("Top highlight height (part of bar)", Range(0, 1)) = 0.3
        _Shade ("Bottom shade", Range(0, 1)) = 0.18
    }

    SubShader
    {
        Tags { "Queue" = "Transparent" "RenderType" = "Transparent" "RenderPipeline" = "UniversalPipeline" "IgnoreProjector" = "True" }

        Blend SrcAlpha OneMinusSrcAlpha, One OneMinusSrcAlpha
        Cull Off
        ZWrite Off
        ZTest Always

        Pass
        {
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"

            struct Attributes
            {
                float3 positionOS : POSITION;
                half4 color : COLOR;
                float2 uv : TEXCOORD0; // world position of the unit the quad belongs to
                float4 shape : TEXCOORD1; // local position (xy), half size (zw; w < 0: shaded fill)
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                half4 color : COLOR;
                float4 shape : TEXCOORD0;
            };

            CBUFFER_START(UnityPerMaterial)
                half _Highlight;
                half _HighlightHeight;
                half _Shade;
            CBUFFER_END

            // Night light map (see LightMapRenderSystem).
            TEXTURE2D(_NightLightTex);
            float4 _NightLightRect; // minX, minY, 1 / width, 1 / height (world units)
            half _NightLightOn;
            half _NightOverlayMin;

            half NightVisibility(float2 lightUv)
            {
                half3 light = SAMPLE_TEXTURE2D_LOD(_NightLightTex, sampler_LinearClamp, lightUv, 0).rgb;
                half lit = max(light.r, max(light.g, light.b));
                return lerp(1.0h, step(_NightOverlayMin, lit), _NightLightOn);
            }

            Varyings Vert(Attributes input)
            {
                Varyings o;
                o.positionCS = TransformObjectToHClip(input.positionOS);
                o.color = input.color;
                o.color.a *= NightVisibility((input.uv - _NightLightRect.xy) * _NightLightRect.zw);
                o.shape = input.shape;
                return o;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                float2 p = input.shape.xy;
                float2 h = abs(input.shape.zw);
                half shaded = input.shape.w < 0.0 ? 1.0h : 0.0h;

                // Pill: rounded box with the radius of half its smaller side.
                float r = min(h.x, h.y);
                float2 q = abs(p) - h + r;
                float d = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
                half coverage = saturate(0.5 - d / max(fwidth(d), 1e-6));

                // Shading in sRGB, like the UI: top stripe toward white, bottom a bit darker.
                half4 color = input.color;
                float t = p.y / max(h.y, 1e-6); // -1 bottom .. 1 top
                float tw = max(fwidth(t), 1e-4);
                half stripe = saturate((t - (1.0 - 2.0 * _HighlightHeight)) / tw + 0.5);
                half3 rgb = color.rgb * (1.0h - _Shade * saturate(-t) * shaded);
                rgb = lerp(rgb, 1.0h, _Highlight * stripe * shaded);

                #if !defined(UNITY_COLORSPACE_GAMMA)
                rgb = SRGBToLinear(rgb);
                #endif

                return half4(rgb, color.a * coverage);
            }
            ENDHLSL
        }
    }
}
