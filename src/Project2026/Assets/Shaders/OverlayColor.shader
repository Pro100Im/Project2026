// Flat vertex-colored quads (HP bars). Used by BatchedQuadMesh: the whole layer is one draw call.
// At night a bar is hidden while its unit stands in the dark, so it does not give away an unlit enemy.
// The uv of every vertex of a bar is the world position of its unit: the light map is read there, in the
// vertex shader, so the bar is shown or hidden as a whole and never half transparent (no texture read per pixel).
Shader "Project2026/OverlayColor"
{
    Properties
    {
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
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                half4 color : COLOR;
            };

            CBUFFER_START(UnityPerMaterial)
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
                // Vertex colors are sRGB (Color32 from config, like SpriteRenderer.color); the pipeline is linear.
                #if !defined(UNITY_COLORSPACE_GAMMA)
                o.color.rgb = SRGBToLinear(o.color.rgb);
                #endif
                return o;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                return input.color;
            }
            ENDHLSL
        }
    }
}
