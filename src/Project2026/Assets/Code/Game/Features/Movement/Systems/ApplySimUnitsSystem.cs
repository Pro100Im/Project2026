using Code.Game.Common.Look;
using Code.Game.Common.Time;
using Code.Game.Features.Level;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Movement.Systems
{
    /// <summary>
    /// Bridge from the arena back to entities after a simulation step: logical position, the cell the unit
    /// stands in, the moving flag and the facing. Components are replaced only when the value changed.
    /// </summary>
    public class ApplySimUnitsSystem : IExecuteSystem
    {
        private const float FlipSpeedRatio = 0.35f;
        private const float FlipInterval = 0.25f;

        // A crowd pushes its units around: a turn to the face or the back takes a real step that way and stays longer.
        private const float LookInterval = 0.5f;
        private const float LookDistance = 0.12f;

        // Nor is a step to the next place around the same target worth a turn.
        private const float LookGoalCells = 1.5f;

        private readonly ITimeService _timeService;
        private readonly IGroup<GameEntity> _maps;
        private readonly IGroup<GameEntity> _simUnits;

        private readonly List<GameEntity> _buffer = new(LevelBuffers.DefaultCapacity);

        public ApplySimUnitsSystem(ITimeService timeService)
        {
            var gameContext = Contexts.sharedInstance.game;

            _timeService = timeService;
            _maps = gameContext.GetGroup(GameMatcher.Arena);

            _simUnits = gameContext.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.SimSlot,
                    GameMatcher.WoldPos,
                    GameMatcher.CurrentCell,
                    GameMatcher.UnitSize));
        }

        public void Execute()
        {
            var map = _maps.GetSingleEntity();

            if (map == null)
                return;

            var arena = map.arena.Value;
            var deltaTime = _timeService.DeltaTime;
            var units = _simUnits.GetEntities(LevelBuffers.Fit(_buffer, arena));

            for (var i = 0; i < units.Count; i++)
            {
                var unit = units[i];
                var slot = unit.simSlot.Value;

                if (arena.UnitAlive[slot] == 0)
                    continue;

                ApplyPosition(arena, unit, slot);
                ApplyMoving(arena, unit, slot, deltaTime);

                // The unit could not reach its patrol point and stopped to think: let it pick another one.
                if (arena.UnitRethinks[slot] != 0)
                {
                    arena.UnitRethinks[slot] = 0;

                    if (unit.hasDefensePatrolCell)
                        unit.RemoveDefensePatrolCell();
                }
            }
        }

        private static void ApplyPosition(LevelArena arena, GameEntity unit, int slot)
        {
            var position = arena.UnitPos[slot];
            var offset = arena.UnitViewOffset[slot];
            var current = unit.woldPos.Value;
            var world = new Vector3(position.x + offset.x, position.y + offset.y, current.z);

            if (world != current)
                unit.ReplaceWoldPos(world);

            // CurrentCell is the origin (bottom-left) cell of the footprint, as before.
            var cellSize = arena.CellSize;
            var size = unit.unitSize.Value;
            var oldCell = unit.currentCell.Value;

            var cell = new Vector3Int(
                arena.OriginX + Mathf.FloorToInt((position.x - ((size.x - 1) * cellSize * 0.5f) - arena.WorldMin.x) / cellSize),
                arena.OriginY + Mathf.FloorToInt((position.y - ((size.y - 1) * cellSize * 0.5f) - arena.WorldMin.y) / cellSize),
                oldCell.z);

            if (cell != oldCell)
                unit.ReplaceCurrentCell(cell);
        }

        private static void ApplyMoving(LevelArena arena, GameEntity unit, int slot, float deltaTime)
        {
            var moving = arena.UnitMoving[slot] != 0 && !unit.isAttacking && !unit.isFreezeDebuff && !unit.isMicroStunDebuff;

            if (unit.isMoving != moving)
                unit.isMoving = moving;

            if (arena.UnitFlipTimer[slot] > 0f)
                arena.UnitFlipTimer[slot] -= deltaTime;

            if (!moving)
                arena.UnitTurnWalk[slot] = 0f;

            if (!moving || !unit.hasSpriteRenderer || arena.UnitFlipTimer[slot] > 0f)
                return;

            // Facing follows the velocity, with a dead zone and a minimum time between turns.
            var velocity = arena.UnitVel[slot];
            var deadZone = arena.UnitSpeed[slot] * FlipSpeedRatio;

            if (velocity.sqrMagnitude < deadZone * deadZone)
                return;

            var look = LookDirection.Side;

            if (unit.hasUnitLook)
            {
                look = IsNearGoal(arena, slot) ? unit.unitLook.Value : LookRule.Resolve(unit.unitLook.Value, velocity);

                if (!Turn(arena, unit, slot, look, velocity.magnitude * deltaTime))
                    return;
            }

            // The front and the back are never mirrored, or the weapon would jump from hand to hand.
            if (look == LookDirection.Side && Mirror(unit.spriteRenderer.Value, velocity.x, deadZone))
                arena.UnitFlipTimer[slot] = Mathf.Max(arena.UnitFlipTimer[slot], FlipInterval);
        }

        private static bool IsNearGoal(LevelArena arena, int slot)
        {
            var distance = arena.CellSize * LookGoalCells;

            return arena.UnitMode[slot] == UnitModes.Point
                && (arena.UnitGoal[slot] - arena.UnitPos[slot]).sqrMagnitude < distance * distance;
        }

        /// <summary>False while the unit has not walked far enough to turn to the new look.</summary>
        private static bool Turn(LevelArena arena, GameEntity unit, int slot, LookDirection look, float step)
        {
            if (look == unit.unitLook.Value)
            {
                arena.UnitTurnWalk[slot] = 0f;
                return true;
            }

            arena.UnitTurnWalk[slot] += step;

            if (arena.UnitTurnWalk[slot] < LookDistance)
                return false;

            arena.UnitTurnWalk[slot] = 0f;
            arena.UnitFlipTimer[slot] = LookInterval;
            unit.ReplaceUnitLook(look);

            return true;
        }

        private static bool Mirror(SpriteRenderer spriteRenderer, float velocityX, float deadZone)
        {
            var flipX = velocityX < 0f;

            if (Mathf.Abs(velocityX) < deadZone || spriteRenderer.flipX == flipX)
                return false;

            spriteRenderer.flipX = flipX;

            return true;
        }
    }
}
