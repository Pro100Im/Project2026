using Entitas;

namespace Code.Game.Features.CastleFx.Systems
{
    /// <summary>
    /// Picks the damage stage of the castle from its health: 0 = whole, +1 for every CastleFx.StageHpFractions
    /// threshold reached, the last one when dead. A new stage swaps the body sprite and restarts StageTime, which
    /// drives the stage's shake and bursts (CastleFxSystem). Healing lowers the stage without bursts.
    /// </summary>
    public class CastleDamageStageSystem : IExecuteSystem
    {
        // Far past every burst and shake.
        private const float SettledTime = 1000f;

        private readonly IGroup<GameEntity> _castles;

        public CastleDamageStageSystem()
        {
            _castles = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.PlayerCastle,
                    GameMatcher.CastleFx,
                    GameMatcher.CastleFxState,
                    GameMatcher.CurrentHealth,
                    GameMatcher.MaxHealth));
        }

        public void Execute()
        {
            // One castle per level; GetSingleEntity does not allocate an enumerator.
            var castle = _castles.GetSingleEntity();

            if (castle == null)
                return;

            var fx = castle.castleFx;
            var state = castle.castleFxState;
            var stage = PickStage(castle, fx.StageHpFractions);

            if (stage == state.Stage)
                return;

            if (state.Stage < 0)
            {
                // First pick (level start): no burst, no shake.
                state.BurstFrom = stage + 1;
                state.StageTime = SettledTime;
            }
            else if (stage > state.Stage)
            {
                state.BurstFrom = state.Stage + 1;
                state.StageTime = 0f;
            }
            else
            {
                state.BurstFrom = stage + 1;
            }

            state.Stage = stage;
            SetBody(castle, fx, stage);
        }

        private static int PickStage(GameEntity castle, float[] fractions)
        {
            var count = fractions != null ? fractions.Length : 0;

            if (castle.isDead || castle.currentHealth.Value <= 0)
                return count + 1;

            var max = (float)castle.maxHealth.Value;
            var health = max > 0f ? castle.currentHealth.Value / max : 1f;
            var stage = 0;

            for (var i = 0; i < count; i++)
            {
                if (health <= fractions[i])
                    stage = i + 1;
            }

            return stage;
        }

        private static void SetBody(GameEntity castle, CastleFx fx, int stage)
        {
            var bodies = fx.StageBodies;

            if (bodies == null || bodies.Length == 0 || !castle.hasSpriteRenderer)
                return;

            var body = bodies[stage < bodies.Length ? stage : bodies.Length - 1];

            if (body == null)
                return;

            castle.ReplaceSprite(body);
            castle.spriteRenderer.Value.sprite = body;
        }
    }
}
