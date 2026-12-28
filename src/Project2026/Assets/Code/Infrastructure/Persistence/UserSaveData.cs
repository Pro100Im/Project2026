using Code.Game.Features.Enemy;
using Code.Game.Features.Town;
using Code.Game.StaticData.Configs;
using System;
using System.Collections.Generic;

namespace Code.Infrastructure.Persistence
{
    public class UserSaveData
    {
        public const int CurrentVersion = 7;

        public int Version = CurrentVersion;
        public string UserId;
        public TownProgressData Town = new();
        public CampaignProgressData Campaign = new();
        public BestiaryProgressData Bestiary = new();
    }

    public class BestiaryProgressData
    {
        // Enemy kinds the player has killed at least once.
        public List<EnemyKind> Discovered = new(32);
    }

    public class TownProgressData
    {
        public int Gold;
        public int Stone;
        public int Crystal;
        public int Wood;
        public int Knowledge;
        public List<TownBuildingProgressData> Buildings = new(8);
        public List<ResearchProgressData> Research = new(8);
        public List<UnitSlotProgressData> UnitSlots = new(3);
        public List<AbilitySlotProgressData> AbilitySlots = new(3);

        public void SetResources(StartingResourcesConfig start)
        {
            Gold = start.Gold;
            Stone = start.Stone;
            Crystal = start.Crystal;
            Wood = start.Wood;
            Knowledge = start.Knowledge;
        }

        // Older saves never drop below the starting amounts.
        public void RaiseToResources(StartingResourcesConfig start)
        {
            Gold = Math.Max(Gold, start.Gold);
            Stone = Math.Max(Stone, start.Stone);
            Crystal = Math.Max(Crystal, start.Crystal);
            Wood = Math.Max(Wood, start.Wood);
            Knowledge = Math.Max(Knowledge, start.Knowledge);
        }

#if UNITY_EDITOR
        public void ClearBuildings()
        {
            Buildings ??= new List<TownBuildingProgressData>(8);
            Buildings.Clear();
        }

        public void ClearResearch()
        {
            Research ??= new List<ResearchProgressData>(8);
            Research.Clear();
        }
#endif
    }

    public class CampaignProgressData
    {
        public List<LevelProgressData> Levels = new(8);

        // The state each map node had when the player last saw it, so map reveal animations play once.
        public List<LevelSeenData> Seen = new(8);

        // Version 3 stored only completion. Migrated into Levels on load.
        public List<string> CompletedLevels;
    }

    public class LevelProgressData
    {
        public string Id;
        public int Stars;
    }

    public class LevelSeenData
    {
        public string Id;
        public int State;
    }

    public class TownBuildingProgressData
    {
        public BuildingType Type;
        public int Level;
    }

    public class ResearchProgressData
    {
        public ResearchId Id;
        public int Level;
    }

    public class UnitSlotProgressData
    {
        public int Slot;
        public UnitKind Kind;
    }

    public class AbilitySlotProgressData
    {
        public int Slot;
        public AbilityKind Kind;
    }
}
