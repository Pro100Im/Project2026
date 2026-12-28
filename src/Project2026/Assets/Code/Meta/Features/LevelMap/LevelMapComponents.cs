using Code.Game.StaticData.Configs;
using Code.Meta.UI.MainMenu;
using Entitas;
using UnityEngine;

namespace Code.Meta.Features.LevelMap
{
    [Meta] public class LevelNode : IComponent { }
    [Meta] public class LevelNodeId : IComponent { public string Value; }
    [Meta] public class LevelNodeRequires : IComponent { public string[] Value; }
    [Meta] public class LevelNodeRequireAll : IComponent { }
    [Meta] public class LevelNodePosition : IComponent { public Vector2 Value; }
    [Meta] public class LevelNodeTitle : IComponent { public string Value; }
    [Meta] public class LevelNodeShapeComponent : IComponent { public LevelNodeShape Value; }
    [Meta] public class LevelNodeIcon : IComponent { public Sprite Value; }
    [Meta] public class LevelNodeWaves : IComponent { public WavesConfig Value; }
    [Meta] public class LevelNodeCompleted : IComponent { }
    [Meta] public class LevelNodeStateComponent : IComponent { public LevelNodeState Value; }
    [Meta] public class LevelNodeStars : IComponent { public int Value; }
    // The state the player last saw this node in; the view animates the difference once.
    [Meta] public class LevelNodeSeenState : IComponent { public LevelNodeState Value; }

    [Meta] public class LevelMapMenuComponent : IComponent { public LevelSelectMenu Value; }
    [Meta] public class LevelMapMenuOpened : IComponent { }
    [Meta] public class LevelMapDirty : IComponent { }
    [Meta] public class LevelMapSize : IComponent { public Vector2 Value; }
    [Meta] public class LevelMapBackground : IComponent { public Sprite Value; }
    [Meta] public class LevelMapVeil : IComponent { public CloudVeilSettings Value; }

    // On the menu entity: id of the node whose briefing is open over the map.
    [Meta] public class LevelBriefingNode : IComponent { public string Value; }

    [Input] public class LevelBriefingOpenRequested : IComponent { public string Value; }
    [Input] public class LevelBriefingCloseRequested : IComponent { }
    [Input] public class LevelMapMenuOpenRequested : IComponent { }
    [Input] public class LevelMapMenuCloseRequested : IComponent { }
    [Input] public class LevelNodeChooseRequested : IComponent { public string Value; }
}

/// <summary>
/// Badge of a level on the map. Circle and Diamond are two looks of ordinary levels, Polygon marks special ones.
/// </summary>
public enum LevelNodeShape
{
    Circle,
    Diamond,
    Polygon
}

/// <summary>
/// Hidden: under the clouds, not drawn. Locked: visible next step, not playable yet.
/// </summary>
public enum LevelNodeState
{
    Locked,
    Available,
    Completed,
    Hidden
}
