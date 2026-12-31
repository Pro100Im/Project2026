using Code.Game.Features.Town;
using Code.Game.StaticData.Research;
using Code.Infrastructure.Persistence;
using System;
using UnityEngine;

namespace Code.Game.StaticData.Configs
{
    /// <summary>One more level of a node: what it costs and which building it needs.</summary>
    [Serializable]
    public class ResearchLevelDefinition
    {
        [field: SerializeField] public int Cost { get; private set; }
        [field: SerializeField] public bool HasBuildingRequirement { get; private set; }
        [field: SerializeField] public BuildingType RequiredBuilding { get; private set; }
        [field: SerializeField] public int RequiredBuildingLevel { get; private set; }

        public ResearchLevelDefinition()
        {
        }

        public ResearchLevelDefinition(int cost)
        {
            Cost = cost;
        }

        public ResearchLevelDefinition(int cost, BuildingType requiredBuilding, int requiredBuildingLevel)
        {
            Cost = cost;
            HasBuildingRequirement = true;
            RequiredBuilding = requiredBuilding;
            RequiredBuildingLevel = requiredBuildingLevel;
        }
    }

    [Serializable]
    public class ResearchNodeDefinition : ResearchBranchEntry
    {
        [field: SerializeField] public ResearchId Id { get; private set; }
        [field: SerializeField] public string Title { get; private set; }
        [field: SerializeField] public string Description { get; private set; }
        [field: SerializeField] public Sprite Icon { get; private set; }
        [field: SerializeField] public int StartingLevel { get; private set; }
        [field: SerializeField] public int Cost { get; private set; }
        [field: SerializeField] public ResearchNodeKind Kind { get; private set; }

        [Tooltip("Levels from the second one. The first level uses the cost and the building of the node; the effect is multiplied by the level.")]
        [field: SerializeField] public ResearchLevelDefinition[] NextLevels { get; private set; } = Array.Empty<ResearchLevelDefinition>();

        // Kept so the flat catalog can be migrated. Layout is bound from the branch.
        [field: SerializeField, HideInInspector] public ResearchId Parent { get; private set; }
        [field: SerializeField, HideInInspector] public ResearchLinkDirection Direction { get; private set; }

        [field: SerializeField] public BuildingType RequiredBuilding { get; private set; }
        [field: SerializeField] public int RequiredBuildingLevel { get; private set; }
        [field: SerializeField] public bool HasBuildingRequirement { get; private set; }

        [SerializeReference] public ResearchEffect Effect;

        // Bound from the branch on every collect, like the parent and the direction.
        [NonSerialized] private int _linkLength = 1;

        public int MaxLevel => 1 + (NextLevels?.Length ?? 0);

        public ResearchNodeDefinition()
        {
        }

        public ResearchNodeDefinition(
            ResearchId id,
            string title,
            string description,
            int cost,
            ResearchEffect effect = null,
            int startingLevel = 0,
            bool hasBuildingRequirement = false,
            BuildingType requiredBuilding = BuildingType.Houses,
            int requiredBuildingLevel = 0,
            ResearchNodeKind kind = ResearchNodeKind.Normal,
            ResearchLevelDefinition[] nextLevels = null)
        {
            Id = id;
            Title = title;
            Description = description;
            Cost = cost;
            Effect = effect;
            StartingLevel = startingLevel;
            HasBuildingRequirement = hasBuildingRequirement;
            RequiredBuilding = requiredBuilding;
            RequiredBuildingLevel = requiredBuildingLevel;
            Kind = kind;
            NextLevels = nextLevels ?? Array.Empty<ResearchLevelDefinition>();
        }

        public void Bind(ResearchId parent, ResearchLinkDirection direction, int linkLength = 1)
        {
            Parent = parent;
            Direction = direction;
            _linkLength = linkLength;
        }

        public int ResolveLevel(IUserProgressService progress)
        {
            var level = progress.TryGetResearchLevel(Id, out var saved) ? saved : StartingLevel;

            if (level < 0)
                level = 0;

            if (level > MaxLevel)
                level = MaxLevel;

            return level;
        }

        public void ApplyTown(TownEntity node, int level)
        {
            node.isResearchNode = true;
            node.AddResearchId(Id);
            node.AddResearchLevel(level);
            node.AddResearchMaxLevel(MaxLevel);
            node.AddResearchStartingLevel(StartingLevel);
            node.AddResearchCost(Cost);
            node.AddResearchDirection(Direction);

            if (MaxLevel > 1)
                node.AddResearchNextLevels(NextLevels);

            if (_linkLength > 1)
                node.AddResearchLinkLength(_linkLength);
            node.AddResearchKind(Kind);
            node.AddResearchTitle(Title);
            node.AddResearchDescription(Description ?? string.Empty);

            if (Icon != null)
                node.AddResearchIcon(Icon);

            if (Parent != ResearchId.None)
                node.AddResearchParent(Parent);

            if (HasBuildingRequirement)
            {
                node.AddResearchRequiredBuilding(RequiredBuilding);
                node.AddResearchRequiredBuildingLevel(RequiredBuildingLevel);
            }

            Effect?.ApplyTown(node);
        }

        public void ApplyGame(GameEntity node, int level)
        {
            node.isResearchNode = true;
            node.AddResearchId(Id);
            node.AddResearchLevel(level);
            node.AddResearchMaxLevel(MaxLevel);
            node.AddResearchStartingLevel(StartingLevel);
            node.AddResearchCost(Cost);

            if (Parent != ResearchId.None)
                node.AddResearchParent(Parent);

            if (HasBuildingRequirement)
            {
                node.AddResearchRequiredBuilding(RequiredBuilding);
                node.AddResearchRequiredBuildingLevel(RequiredBuildingLevel);
            }

            Effect?.ApplyGame(node);
        }

        public void AssignIconIfEmpty(Sprite icon)
        {
            if (Icon == null && icon != null)
                Icon = icon;
        }
    }
}
