using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Tilemaps;

namespace Code.Game.Common.Render
{
    /// RuleTile that treats a list of other tiles as itself when matching neighbours.
    /// Used by the road brushes so hand-placed round pieces join them without an edge.
    [CreateAssetMenu(menuName = "2D/Tiles/Sibling Rule Tile")]
    public class SiblingRuleTile : RuleTile
    {
        public List<TileBase> m_Siblings = new();

        public override bool RuleMatch(int neighbor, TileBase other)
        {
            if (other is RuleOverrideTile overrideTile)
                other = overrideTile.m_InstanceTile;

            bool same = other == this || (other != null && m_Siblings.Contains(other));
            switch (neighbor)
            {
                case TilingRuleOutput.Neighbor.This: return same;
                case TilingRuleOutput.Neighbor.NotThis: return !same;
            }

            return true;
        }
    }
}
