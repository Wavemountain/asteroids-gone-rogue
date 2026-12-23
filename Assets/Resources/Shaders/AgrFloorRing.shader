// Floor hazard / boost mark. Transparent ring so the arena grid stays visible.
// Shader.Find("AGR/FloorRing"). Resources so builds keep it.
Shader "AGR/FloorRing"
{
    Properties
    {
        _Color ("Color", Color) = (0.761, 0.271, 0.227, 1)
        _FillColor ("Fill Color", Color) = (0.761, 0.271, 0.227, 1)
        _RingAlpha ("Ring Alpha", Range(0,1)) = 0.72
        _FillAlpha ("Fill Alpha", Range(0,1)) = 0.15
        _RingInner ("Ring Inner", Range(0,1)) = 0.86
    }
    SubShader
    {
        Tags { "Queue"="Transparent" "RenderType"="Transparent" "IgnoreProjector"="True" }
        Blend SrcAlpha OneMinusSrcAlpha
        ZWrite Off
        ZTest LEqual
        Cull Off
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            fixed4 _Color;
            fixed4 _FillColor;
            float _RingAlpha;
            float _FillAlpha;
            float _RingInner;
            struct v2f
            {
                float4 pos : SV_POSITION;
                float2 uv : TEXCOORD0;
            };
            v2f vert(appdata_base v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = v.texcoord;
                return o;
            }
            fixed4 frag(v2f i) : SV_Target
            {
                float2 p = (i.uv * 2.0) - 1.0;
                float r = length(p);
                float fw = max(fwidth(r), 0.001);
                float outer = 1.0 - smoothstep(1.0 - fw, 1.0 + fw, r);
                float inner = smoothstep(_RingInner - fw, _RingInner + fw, r);
                float ring = saturate(outer * inner);
                float fill = (1.0 - inner) * outer;
                float alpha = (ring * _RingAlpha) + (fill * _FillAlpha);
                fixed3 rgb = lerp(_FillColor.rgb, _Color.rgb, ring);
                return fixed4(rgb, saturate(alpha) * _Color.a);
            }
            ENDCG
        }
    }
    Fallback "Unlit/Transparent"
}
