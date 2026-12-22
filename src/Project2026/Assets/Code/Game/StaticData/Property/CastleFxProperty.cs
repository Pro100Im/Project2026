using Code.Game.Features.CastleFx;
using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    /// <summary>
    /// Idle and damage visuals of the castle (CastleDamageStageSystem, CastleFxSystem).
    /// Stage 0 is a whole castle; every fraction of StageHpFractions the health drops to adds a stage; death is the last
    /// one (StageHpFractions.Length + 1). StageBodies / StageShakes are indexed by stage, Slots by the prefab's
    /// CastleFxRegistrar renderers.
    /// </summary>
    [Serializable]
    public class CastleFxProperty : EntityProperty
    {
        [field: SerializeField] public float[] StageHpFractions { get; private set; } = { 0.75f, 0.5f, 0.25f };
        [field: SerializeField] public Sprite[] StageBodies { get; private set; } = Array.Empty<Sprite>();
        [field: SerializeField] public CastleShake[] StageShakes { get; private set; } = Array.Empty<CastleShake>();
        [field: SerializeField] public CastleFxSlot[] Slots { get; private set; } = Array.Empty<CastleFxSlot>();
        [field: SerializeField] public float BreathAmplitude { get; private set; } = 0.012f;
        [field: SerializeField] public float BreathSpeed { get; private set; } = 0.8f;

        protected override void Add(GameEntity entity)
        {
            entity.ReplaceCastleFx(StageHpFractions, StageBodies, StageShakes, Slots, BreathAmplitude, BreathSpeed);

            if (!entity.hasCastleFxState)
                entity.AddCastleFxState(-1, 0, 0f, 0f);
        }

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasCastleFx)
                entity.RemoveCastleFx();

            if (entity.hasCastleFxState)
                entity.RemoveCastleFxState();
        }
    }
}
