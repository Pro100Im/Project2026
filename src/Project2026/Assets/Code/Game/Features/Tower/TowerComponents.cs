using Code.Game.Features.Town;
using Code.Game.StaticData.Configs;
using Code.Meta.Features.Game;
using Entitas;
using Entitas.CodeGeneration.Attributes;
using UnityEngine;

namespace Code.Game.Features.Tower
{
    [Game] public class Tower : IComponent { }
    [Game] public class TowerPlace : IComponent { }
    [Game] public class TowerBuildRequest : IComponent { public TowerKind Value; }
    [Game] public class TowerUpgrade : IComponent { public EntityConfig[] Value; }
    [Game] public class TowerUpgradeIcon : IComponent { public Sprite[] Value; }
    [Game] public class TowerUpgradePrice : IComponent { public int[] Value; }
    [Game] public class TowerUpgradeRequest : IComponent { public int Value; }

    // Sprite frames of a tower, picked by TowerAnimationSystem from the state of its attack.
    [Game] public class TowerAnim : IComponent
    {
        public Sprite[] Idle;
        public Sprite[] Windup;
        public Sprite[] Shot;
        public Sprite[] Recharge;
        public float IdleFps;
        public float ShotFps;
    }

    // A tower the build menu offers: one entity per TowerRoster entry.
    [Game] public class TowerOption : IComponent { }
    [Game] public class TowerKindComponent : IComponent { public TowerKind Value; }
    [Game] public class TowerOptionConfig : IComponent { public EntityConfig Value; }
    [Game] public class TowerBuildPrice : IComponent { public int Value; }
    [Game] public class TowerOptionDefault : IComponent { }
    [Game] public class TowerOptionAvailable : IComponent { }

    [Game] public class TowerRequiredBuilding : IComponent { public BuildingType Value; }

    // Set after a build or an upgrade put base attack values on the tower; research bonuses are applied on top once.
    [Game] public class TowerStatsPending : IComponent { }

    [Meta] public class TowerMenuComponent : IComponent { public TowerMenu Value; }
    [Meta] public class TowerOpenBuildMenu : IComponent { }
    [Meta] public class TowerOpenUpgradeMenu : IComponent { }
    [Meta] public class TowerMenuCloseRequest : IComponent { }
}

public enum TowerKind
{
    None,
    Archer,
    Ice,
    Fire,
    Chaos,
    Light,
    Lightning
}
