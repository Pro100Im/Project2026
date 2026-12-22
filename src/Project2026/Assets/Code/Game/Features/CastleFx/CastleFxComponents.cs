using Entitas;
using System;
using UnityEngine;

namespace Code.Game.Features.CastleFx
{
    // Visual data of the castle from CastleFxProperty (arrays shared with the config, never copied).
    [Game] public class CastleFx : IComponent
    {
        public float[] StageHpFractions;
        public Sprite[] StageBodies;
        public CastleShake[] StageShakes;
        public CastleFxSlot[] Slots;
        public float BreathAmplitude;
        public float BreathSpeed;
    }

    // Effect renderers of the castle prefab (index-aligned with CastleFx.Slots) and the transform that breathes and shakes.
    [Game] public class CastleFxSlots : IComponent
    {
        public SpriteRenderer[] Renderers;
        public Transform Motion;
        public Vector3 MotionRest;
    }

    // Advanced in place by CastleDamageStageSystem / CastleFxSystem only. Stage -1 = not picked yet.
    // Once slots with FromStage in BurstFrom..Stage play their burst (a big hit may skip stages: all of them burst).
    [Game] public class CastleFxState : IComponent
    {
        public int Stage;
        public int BurstFrom;
        public float StageTime;
        public float Time;
    }

    [Serializable]
    public class CastleShake
    {
        public float Amplitude;
        public float Duration;
    }

    /// <summary>
    /// One effect renderer of the castle. A loop plays while the stage is in FromStage..ToStage (ToStage -1 = to the end);
    /// a Once slot plays one time, Delay seconds after the castle enters FromStage, then hides.
    /// </summary>
    [Serializable]
    public class CastleFxSlot
    {
        public string Name;
        public Sprite[] Frames = Array.Empty<Sprite>();
        public float Fps = 10f;
        public Color Tint = Color.white;
        public int FromStage;
        public int ToStage = -1;
        public bool Once;
        public float Delay;
    }
}
