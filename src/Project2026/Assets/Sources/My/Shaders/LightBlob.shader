// One night light: a soft round blob added to the light map (see LightMapRenderSystem). All lights of a frame
// are quads of one mesh, so the whole light map is a single draw call.
// The mesh is in world units; _NightLightRect (minX, minY, 1 / width, 1 / height) maps the level to the texture,
// so no camera is involved. Vertex color is the light color, vertex alpha its intensity as 0..4.
Shader "Project2026/LightBlob"
{
    Properties
    {
    }

    SubShader
    {
        Tags { "Queue" = "Transparent" "RenderType" = "Transparent" "RenderPipeline" = "UniversalPipeline" "IgnoreProjector" = "True" }

        Blend One One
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
                float2 uv : TEXCOORD0;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                half3 color : COLOR;
                float2 uv : TEXCOORD0;
            };

            CBUFFER_START(UnityPerMaterial)
            CBUFFER_END

            float4 _NightLightRect;

            Varyings Vert(Attributes input)
            {
                Varyings o;

                float2 mapUv = (input.positionOS.xy - _NightLightRect.xy) * _NightLightRect.zw;
                float2 clip = mapUv * 2.0 - 1.0;

                // Texture row 0 is the top of a render target here: flip so the world min lands at v = 0.
                #if UNITY_UV_STARTS_AT_TOP
                clip.y = -clip.y;
                #endif

                o.positionCS = float4(clip, 0.5, 1.0);

                // Vertex colors are sRGB (Color32 from config); the light map is linear.
                half3 color = input.color.rgb;
                #if !defined(UNITY_COLORSPACE_GAMMA)
                color = SRGBToLinear(color);
                #endif

                o.color = color * (input.color.a * 4.0h);
                o.uv = input.uv * 2.0 - 1.0;
                return o;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                // Smoothstep, then squared: the light map is linear, the eye is not. Squared (about gamma 2),
                // the brightness as seen follows the smoothstep and fades out with no visible rim.
                half falloff = saturate(1.0h - length(input.uv));
                falloff = falloff * falloff * (3.0h - 2.0h * falloff);
                falloff *= falloff;
                return half4(input.color * falloff, 0.0h);
            }
            ENDHLSL
        }
    }
}
