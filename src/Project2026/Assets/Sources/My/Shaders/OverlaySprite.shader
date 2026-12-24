// Textured quads tinted by the vertex color (reward coins). Used by BatchedQuadMesh: the whole layer is one draw call.
// Lit like the sprites: at night the color is multiplied by the level light map (see LightMapRenderSystem),
// so coins in the dark are as dark as the ground they lie on. _Emissive = 1 ignores the night (tower beams).
Shader "Project2026/OverlaySprite"
{
    Properties
    {
        _MainTex("Texture", 2D) = "white" {}
        _Emissive("Glows at night", Range(0, 1)) = 0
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

            TEXTURE2D(_MainTex);
            SAMPLER(sampler_MainTex);

            CBUFFER_START(UnityPerMaterial)
                float4 _MainTex_ST;
                half _Emissive;
            CBUFFER_END

            struct Attributes
            {
                float3 positionOS : POSITION;
                half4 color : COLOR;
                float2 uv : TEXCOORD0;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                half4 color : COLOR;
                float2 uv : TEXCOORD0;
                float2 lightUv : TEXCOORD1;
            };

            // Night light map, global: one texture over the whole level, addressed by world position.
            TEXTURE2D(_NightLightTex);
            float4 _NightLightRect; // minX, minY, 1 / width, 1 / height (world units)
            half _NightLightOn;
            half _NightLightMax;

            Varyings Vert(Attributes input)
            {
                Varyings o;
                o.positionCS = TransformObjectToHClip(input.positionOS);
                o.color = input.color;
                // Vertex colors are sRGB (Color32, like SpriteRenderer.color); the pipeline is linear.
                #if !defined(UNITY_COLORSPACE_GAMMA)
                o.color.rgb = SRGBToLinear(o.color.rgb);
                #endif
                o.uv = input.uv;
                o.lightUv = (TransformObjectToWorld(input.positionOS).xy - _NightLightRect.xy) * _NightLightRect.zw;
                return o;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                half4 color = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, input.uv) * input.color;

                half3 light = SAMPLE_TEXTURE2D(_NightLightTex, sampler_LinearClamp, input.lightUv).rgb;
                color.rgb *= lerp(half3(1.0h, 1.0h, 1.0h), min(light, _NightLightMax), _NightLightOn * (1.0h - _Emissive));
                return color;
            }
            ENDHLSL
        }
    }
}
