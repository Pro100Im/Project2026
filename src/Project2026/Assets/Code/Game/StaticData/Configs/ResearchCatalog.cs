using Code.Game.StaticData.Research;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.StaticData.Configs
{
    [CreateAssetMenu(menuName = "Town/Research Catalog")]
    public class ResearchCatalog : ScriptableObject
    {
        public const string AssetPath = "Assets/Configs/Research/ResearchCatalog.asset";

        [field: SerializeField] public float NodeSpacing { get; private set; } = 108f;

        [Tooltip("Seconds of a running wave between two payouts of the researched mana income.")]
        [field: SerializeField, Min(0.1f)] public float ManaIncomeInterval { get; private set; } = 3f;

        [Tooltip("Enemy that the bonus pig research adds to a wave.")]
        [field: SerializeField] public EntityConfig BonusPig { get; private set; }

        [Tooltip("Clouds over the not yet reachable part of the tree.")]
        [field: SerializeField] public CloudVeilSettings Veil { get; private set; } = CloudVeilSettings.ForResearch();
        [field: SerializeField] public ResearchBranchDefinition[] Branches { get; private set; }

        [field: SerializeField, HideInInspector] public ResearchNodeDefinition[] Nodes { get; private set; }

        [SerializeField] private EntityConfig _veteranKnight;
        [SerializeField] private EntityConfig _eliteKnight;
        [SerializeField] private Sprite _knightIcon;
        [SerializeField] private Sprite _blockIcon;
        [SerializeField] private Sprite _goldIcon;
        [SerializeField] private Sprite _fireIcon;
        [SerializeField] private Sprite _defenseIcon;
        [SerializeField] private Sprite _archerIcon;
        [SerializeField] private Sprite _pawnIcon;
        [SerializeField] private Sprite _iceTowerIcon;
        [SerializeField] private Sprite _fireTowerIcon;
        [SerializeField] private Sprite _chaosTowerIcon;
        [SerializeField] private Sprite _lightTowerIcon;
        [SerializeField] private Sprite _lightningTowerIcon;
        [SerializeField] private Sprite _microStunIcon;

        private void OnEnable()
        {
#if UNITY_EDITOR
            if (!Application.isPlaying && HasLegacyNodes && !HasBranches)
            {
                UnityEditor.EditorApplication.delayCall -= MigrateLegacyNodes;
                UnityEditor.EditorApplication.delayCall += MigrateLegacyNodes;
            }
#endif
            if (HasBranches || HasLegacyNodes)
            {
                PrepareNodes();
                return;
            }

            ApplyDefaults();
        }

        public void ApplyDefaults()
        {
            NodeSpacing = 108f;
            Branches = ResearchCatalogDefaults.CreateBranches();
            Nodes = System.Array.Empty<ResearchNodeDefinition>();
            PrepareNodes();
        }

        public void Collect(List<ResearchNodeDefinition> result)
        {
            result.Clear();

            if (HasBranches)
            {
                for (var i = 0; i < Branches.Length; i++)
                    CollectBranch(Branches[i], ResearchId.None, result);

                return;
            }

            if (!HasLegacyNodes)
                return;

            for (var i = 0; i < Nodes.Length; i++)
            {
                if (Nodes[i] != null)
                    result.Add(Nodes[i]);
            }
        }

        public void MigrateLegacyNodes()
        {
#if UNITY_EDITOR
            if (Application.isPlaying || HasBranches || !HasLegacyNodes)
                return;

            Branches = ResearchCatalogMigration.FromFlat(Nodes);
            Nodes = System.Array.Empty<ResearchNodeDefinition>();
            PrepareNodes();
            UnityEditor.EditorUtility.SetDirty(this);
#endif
        }

        private bool HasBranches => Branches != null && Branches.Length > 0;

        private bool HasLegacyNodes => Nodes != null && Nodes.Length > 0;

        private static void CollectBranch(
            ResearchBranchDefinition branch,
            ResearchId anchor,
            List<ResearchNodeDefinition> result)
        {
            if (branch?.Entries == null)
                return;

            var previous = anchor;
            // Only the first node of the branch sits farther from the anchor.
            var linkLength = branch.Distance;

            for (var i = 0; i < branch.Entries.Length; i++)
            {
                switch (branch.Entries[i])
                {
                    case ResearchNodeDefinition node:
                        node.Bind(previous, branch.Direction, linkLength);
                        linkLength = 1;
                        result.Add(node);
                        previous = node.Id;
                        break;
                    case ResearchBranchDefinition nested:
                        CollectBranch(nested, previous, result);
                        break;
                }
            }
        }

        private void PrepareNodes()
        {
            if (HasBranches)
            {
                for (var i = 0; i < Branches.Length; i++)
                    PrepareBranch(Branches[i]);

                return;
            }

            if (!HasLegacyNodes)
                return;

            for (var i = 0; i < Nodes.Length; i++)
                PrepareNode(Nodes[i]);
        }

        private void PrepareBranch(ResearchBranchDefinition branch)
        {
            if (branch?.Entries == null)
                return;

            for (var i = 0; i < branch.Entries.Length; i++)
            {
                switch (branch.Entries[i])
                {
                    case ResearchNodeDefinition node:
                        PrepareNode(node);
                        break;
                    case ResearchBranchDefinition nested:
                        PrepareBranch(nested);
                        break;
                }
            }
        }

        private void PrepareNode(ResearchNodeDefinition node)
        {
            if (node == null)
                return;

            node.AssignIconIfEmpty(IconFor(node.Id));

            if (node.Effect is not KnightUnlockResearchEffect unlock)
                return;

            unlock.Config = unlock.Priority <= 1 ? _veteranKnight : _eliteKnight;
        }

        private Sprite IconFor(ResearchId id)
        {
            switch (id)
            {
                case ResearchId.Knights:
                case ResearchId.VeteranKnight:
                case ResearchId.EliteKnight:
                    return _knightIcon;
                case ResearchId.Block1:
                case ResearchId.Block2:
                case ResearchId.Block3:
                case ResearchId.Block4:
                case ResearchId.Block5:
                    return _blockIcon;
                case ResearchId.Gold1:
                case ResearchId.Gold2:
                case ResearchId.Gold3:
                case ResearchId.Gold4:
                case ResearchId.Gold5:
                    return _goldIcon;
                case ResearchId.Fire1:
                case ResearchId.Fire2:
                case ResearchId.Fire3:
                case ResearchId.Fire4:
                case ResearchId.Fire5:
                    return _fireIcon;
                case ResearchId.Defense1:
                case ResearchId.Defense2:
                case ResearchId.Defense3:
                case ResearchId.Defense4:
                case ResearchId.Defense5:
                    return _defenseIcon;
                case ResearchId.Archers:
                    return _archerIcon;
                case ResearchId.Pawns:
                    return _pawnIcon;
                case ResearchId.IceTower:
                case ResearchId.IceTower2:
                case ResearchId.IceTower3:
                case ResearchId.IceArea1:
                case ResearchId.IceArea2:
                case ResearchId.IceArea3:
                    return _iceTowerIcon;
                case ResearchId.MagicFire:
                    return _fireIcon;
                case ResearchId.FireTower:
                case ResearchId.FireTower2:
                case ResearchId.FireTower3:
                case ResearchId.FireArea1:
                case ResearchId.FireArea2:
                case ResearchId.FireArea3:
                    return _fireTowerIcon;
                case ResearchId.ChaosTower:
                case ResearchId.ChaosTower2:
                case ResearchId.ChaosTower3:
                    return _chaosTowerIcon;
                case ResearchId.LightTower:
                case ResearchId.LightTower2:
                case ResearchId.LightTower3:
                    return _lightTowerIcon;
                case ResearchId.LightningTower:
                case ResearchId.LightningTower2:
                case ResearchId.LightningTower3:
                    return _lightningTowerIcon;
                case ResearchId.MicroStun1:
                case ResearchId.MicroStun2:
                case ResearchId.MicroStun3:
                case ResearchId.MicroStun4:
                case ResearchId.MicroStun5:
                case ResearchId.MicroStun6:
                case ResearchId.MicroStun7:
                case ResearchId.MicroStun8:
                case ResearchId.MicroStun9:
                case ResearchId.MicroStun10:
                case ResearchId.MicroStun11:
                case ResearchId.MicroStun12:
                case ResearchId.MicroStun13:
                case ResearchId.MicroStun14:
                case ResearchId.MicroStun15:
                    return _microStunIcon;
                case ResearchId.FireBurnDamage1:
                case ResearchId.FireBurnDamage2:
                case ResearchId.FireBurnDuration1:
                case ResearchId.FireBurnDuration2:
                    return _fireIcon;
                case ResearchId.ArcherTower:
                case ResearchId.ArcherTower2:
                case ResearchId.ArcherTower3:
                case ResearchId.ArcherSpeed:
                case ResearchId.ArcherRange:
                case ResearchId.IceSpeed:
                case ResearchId.IceRange:
                case ResearchId.FireTowerSpeed:
                case ResearchId.FireTowerRange:
                case ResearchId.ChaosSpeed:
                case ResearchId.ChaosRange:
                case ResearchId.LightSpeed:
                case ResearchId.LightRange:
                case ResearchId.LightningSpeed:
                case ResearchId.LightningRange:
                    return _archerIcon;
                case ResearchId.ArcherDamage:
                case ResearchId.IceDamage:
                case ResearchId.FireTowerDamage:
                case ResearchId.ChaosDamage:
                case ResearchId.LightDamage:
                case ResearchId.LightningDamage:
                    return _fireIcon;
                case ResearchId.ArcherDiscount:
                case ResearchId.IceDiscount:
                case ResearchId.FireTowerDiscount:
                case ResearchId.ChaosDiscount:
                case ResearchId.LightDiscount:
                case ResearchId.LightningDiscount:
                    return _goldIcon;
                default:
                    return null;
            }
        }
    }
}
