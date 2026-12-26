// Shared sprite shader for every SpriteRenderer / TilemapRenderer in the game (based on URP Sprite-Unlit-Default).
// Unlit (no 2D light passes). At night the color is multiplied by the level light
// map (global _NightLightTex, drawn by LightMapRenderSystem); by day _NightLightOn is 0 and nothing changes.
// SRP Batcher compatible. The hit flash is a per-material value: a flashing
// renderer temporarily swaps to one of a few shared "flash step" materials (see HitFlashMaterials), so no
// renderer ever needs a MaterialPropertyBlock and everything at _FlashAmount = 0 batches together.
Shader "Project2026/SpriteUnlitFlash"
{
    Properties
    {
        _MainTex("Sprite Texture", 2D) = "white" {}
        _FlashAmount("Flash Amount", Range(0, 1)) = 0
        _Highlight("Highlight (alpha = strength)", Color) = (1,1,1,0)
        [MaterialToggle] _ZWrite("ZWrite", Float) = 0

        [HideInInspector] _Color("Tint", Color) = (1,1,1,1)
        [HideInInspector] PixelSnap("Pixel snap", Float) = 0
        [HideInInspector] _RendererColor("RendererColor", Color) = (1,1,1,1)
        [HideInInspector] _AlphaTex("External Alpha", 2D) = "white" {}
        [HideInInspector] _EnableExternalAlpha("Enable External Alpha", Float) = 0
    }

    SubShader
    {
        Tags { "Queue" = "Transparent" "RenderType" = "Transparent" "RenderPipeline" = "UniversalPipeline" }

        Blend SrcAlpha OneMinusSrcAlpha, One OneMinusSrcAlpha
        Cull Off
        ZWrite [_ZWrite]

        Pass
        {
            HLSLPROGRAM
            #include "Packages/com.unity.render-pipelines.universal/Shaders/2D/Include/Core2D.hlsl"

            #pragma vertex FlashVertex
            #pragma fragment FlashFragment

            struct Attributes
            {
                COMMON_2D_INPUTS
                half4 color : COLOR;
                UNITY_SKINNED_VERTEX_INPUTS
            };

            struct Varyings
            {
                COMMON_2D_OUTPUTS
                half4 color : COLOR;
                float2 lightUv : TEXCOORD4;
            };

            #include "Packages/com.unity.render-pipelines.universal/Shaders/2D/Include/2DCommon.hlsl"

            #pragma multi_compile_instancing
            #pragma multi_compile _ DEBUG_DISPLAY SKINNED_SPRITE

            // Do not ifdef the properties: the SRP Batcher needs one layout.
            CBUFFER_START(UnityPerMaterial)
                half4 _Color;
                half _FlashAmount;
                half4 _Highlight;
            CBUFFER_END

            // Night light map, global: one texture over the whole level, addressed by world position.
            TEXTURE2D(_NightLightTex);
            float4 _NightLightRect; // minX, minY, 1 / width, 1 / height (world units)
            half _NightLightOn;
            half _NightLightMax;

            Varyings FlashVertex(Attributes input)
            {
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_SKINNED_VERTEX_COMPUTE(input);
                input.positionOS = UnityFlipSprite(input.positionOS, unity_SpriteProps.xy);

                Varyings o = CommonUnlitVertex(input);
                o.color = input.color * _Color * unity_SpriteColor;
                o.lightUv = (TransformObjectToWorld(input.positionOS).xy - _NightLightRect.xy) * _NightLightRect.zw;
                return o;
            }

            half4 FlashFragment(Varyings input) : SV_Target
            {
                half4 color = CommonUnlitFragment(input, input.color);

                // The highlight comes before the light: it must not give away a unit in the dark.
                color.rgb = saturate(color.rgb + _Highlight.rgb * _Highlight.a);

                half3 light = SAMPLE_TEXTURE2D(_NightLightTex, sampler_LinearClamp, input.lightUv).rgb;
                color.rgb *= lerp(half3(1.0h, 1.0h, 1.0h), min(light, _NightLightMax), _NightLightOn);

                // The hit flash comes after the light: it stays white at night.
                color.rgb = lerp(color.rgb, half3(1.0h, 1.0h, 1.0h), saturate(_FlashAmount));
                return color;
            }
            ENDHLSL
        }
    }

    Fallback "Sprites/Default"
}
