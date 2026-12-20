using System;
using UnityEngine;

namespace Code.Game.StaticData.Configs
{
    [Serializable]
    public abstract class ResearchBranchEntry
    {
    }

    [Serializable]
    public class ResearchBranchDefinition : ResearchBranchEntry
    {
        [field: SerializeField] public string Name { get; private set; } = "Branch";
        [field: SerializeField] public ResearchLinkDirection Direction { get; private set; }

        [Tooltip("Steps from the anchor to the first node; 0 and 1 are one step.")]
        [field: SerializeField, Min(0)] public int Distance { get; private set; }
        [SerializeReference] public ResearchBranchEntry[] Entries = Array.Empty<ResearchBranchEntry>();

        public ResearchBranchDefinition()
        {
        }

        public ResearchBranchDefinition(string name, ResearchLinkDirection direction, ResearchBranchEntry[] entries, int distance = 1)
        {
            Distance = distance;
            Name = string.IsNullOrEmpty(name) ? "Branch" : name;
            Direction = direction;
            Entries = entries ?? Array.Empty<ResearchBranchEntry>();
        }
    }
}
