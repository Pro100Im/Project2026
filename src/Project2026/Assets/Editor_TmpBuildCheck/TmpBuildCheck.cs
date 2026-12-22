#if UNITY_EDITOR
using System; using System.Collections; using System.Collections.Generic; using System.IO; using System.Linq; using System.Reflection; using System.Text;
using Code.Game.Common.UI; using Code.Game.Features.Town; using Code.Game.StaticData.Configs; using Code.Meta.Features.Town;
using UnityEditor; using UnityEngine; using UnityEngine.UIElements;
[InitializeOnLoad]
static class TmpBuildCheck
{
    const string Out = "C:/Users/Elite/AppData/Local/Temp/claude/s/037404796557/scratchpad/";
    const BindingFlags BF = BindingFlags.NonPublic | BindingFlags.Instance;
    static StringBuilder log = new StringBuilder();
    static int ticks; static List<Doc> docs = new List<Doc>(); static int clicks;
    class Doc { public RenderTexture rt; public GameObject go; public PanelSettings ps; public VisualElement root; public ScrollView sv; public List<Button> buttons; }
    static TmpBuildCheck()
    {
        if (SessionState.GetBool("TmpBuildCheck5", false) || EditorApplication.isPlayingOrWillChangePlaymode) return;
        SessionState.SetBool("TmpBuildCheck5", true);
        EditorApplication.delayCall += () => { try { for (int i = 0; i < 3; i++) docs.Add(Make()); EditorApplication.update += Tick; } catch (Exception e) { File.WriteAllText(Out + "check.txt", e.ToString()); } };
    }
    static Doc Make()
    {
        var d = new Doc();
        d.ps = UnityEngine.Object.Instantiate(AssetDatabase.LoadAssetAtPath<PanelSettings>("Assets/UI Toolkit/Town/TownScreenPanel.asset"));
        d.rt = new RenderTexture(1920, 1080, 24); d.ps.targetTexture = d.rt; d.ps.clearColor = true; d.ps.colorClearValue = new Color(.2f, .45f, .45f);
        d.go = new GameObject("tmp") { hideFlags = HideFlags.HideAndDontSave }; d.go.SetActive(false);
        var ui = d.go.AddComponent<UIDocument>(); ui.panelSettings = d.ps;
        ui.visualTreeAsset = AssetDatabase.LoadAssetAtPath<VisualTreeAsset>("Assets/UI Toolkit/Town/TownBuildMenu.uxml");
        d.go.SetActive(true); d.root = ui.rootVisualElement;
        var menu = d.root.Q("TownBuildMenu"); menu.RemoveFromClassList("hide"); menu.style.display = DisplayStyle.Flex;
        d.sv = d.root.Q<ScrollView>("TownBuildScroll"); d.sv.AddManipulator(new ScrollDragManipulator());
        var holder = new GameObject("tmp2") { hideFlags = HideFlags.HideAndDontSave }; holder.transform.parent = d.go.transform;
        var c = holder.AddComponent<TownBuildMenu>(); var t = typeof(TownBuildMenu);
        t.GetField("_grid", BF).SetValue(c, d.root.Q("TownBuildGrid"));
        t.GetField("_slotTemplate", BF).SetValue(c, AssetDatabase.LoadAssetAtPath<VisualTreeAsset>("Assets/UI Toolkit/Town/TownBuildSlot.uxml"));
        var sf = t.GetField("_slots", BF); var slots = (IDictionary)sf.GetValue(c); var lt = sf.FieldType.GetGenericArguments()[1];
        foreach (BuildingType b in Enum.GetValues(typeof(BuildingType))) slots[b] = Activator.CreateInstance(lt);
        foreach (var g in AssetDatabase.FindAssets("t:TownBuildingConfig"))
        {
            var cfg = AssetDatabase.LoadAssetAtPath<TownBuildingConfig>(AssetDatabase.GUIDToAssetPath(g));
            for (int i = 0; i < cfg.Levels.Length; i++)
            {
                var s = cfg.Type == BuildingType.Houses ? TownBuildSlotState.Built : cfg.Type == BuildingType.GoldMine ? TownBuildSlotState.Unaffordable : cfg.Type == BuildingType.StoneMine ? TownBuildSlotState.Locked : TownBuildSlotState.Available;
                if (docs.Count == 0 && cfg.Type == BuildingType.Houses && i == 1) s = TownBuildSlotState.Available;
                c.SetSlot(cfg.Type, i, cfg.Levels[i], s, null);
            }
        }
        d.buttons = d.root.Query<Button>("Slot").ToList();
        foreach (var b in d.buttons) b.clickable = new Clickable(() => clicks++);
        return d;
    }
    static void Send<T>(Doc d, T e) where T : EventBase { using (e) d.root.panel.visualTree.SendEvent(e); }
    static Event M(EventType t, Vector2 p) => new Event { type = t, mousePosition = p, button = 0, clickCount = 1 };
    static Touch T(TouchPhase ph, Vector2 p, Vector2 dl) => new Touch { fingerId = 0, phase = ph, position = p, deltaPosition = dl, deltaTime = .016f, tapCount = 1, pressure = 1, maximumPossiblePressure = 1 };
    static void Mouse(Doc d, string name, Vector2 from, float dx)
    {
        d.sv.scrollOffset = Vector2.zero; clicks = 0;
        Send(d, PointerDownEvent.GetPooled(M(EventType.MouseDown, from)));
        for (int i = 1; i <= 10 && dx != 0; i++) Send(d, PointerMoveEvent.GetPooled(M(EventType.MouseDrag, from + new Vector2(dx * i / 10, 0))));
        Send(d, PointerUpEvent.GetPooled(M(EventType.MouseUp, from + new Vector2(dx, 0))));
        log.AppendLine($"mouse {name}: offset={d.sv.scrollOffset.x} clicks={clicks}");
    }
    static void Finger(Doc d, string name, Vector2 from, float dx)
    {
        d.sv.scrollOffset = Vector2.zero; clicks = 0; var st = new Vector2(dx / 10, 0);
        Send(d, PointerDownEvent.GetPooled(T(TouchPhase.Began, from, Vector2.zero)));
        for (int i = 1; i <= 10 && dx != 0; i++) Send(d, PointerMoveEvent.GetPooled(T(TouchPhase.Moved, from + st * i, st)));
        Send(d, PointerUpEvent.GetPooled(T(TouchPhase.Ended, from + new Vector2(dx, 0), Vector2.zero)));
        log.AppendLine($"touch {name}: offset={d.sv.scrollOffset.x} clicks={clicks}");
    }
    static void Tick()
    {
        ticks++; EditorApplication.QueuePlayerLoopUpdate();
        try
        {
            if (ticks == 20) docs[1].sv.scrollOffset = new Vector2(99999, 0);
            if (ticks == 80)
            {
                for (int i = 0; i < 2; i++)
                {
                    RenderTexture.active = docs[i].rt; var tex = new Texture2D(1920, 1080, TextureFormat.RGBA32, false);
                    tex.ReadPixels(new Rect(0, 0, 1920, 1080), 0, 0); tex.Apply(); RenderTexture.active = null;
                    File.WriteAllBytes(Out + "shot" + i + ".png", tex.EncodeToPNG());
                }
                var d = docs[2];
                log.AppendLine($"scroll={d.sv.layout} viewport={d.sv.contentViewport.layout} content={d.sv.contentContainer.layout} high={d.sv.horizontalScroller.highValue} endOffset={docs[1].sv.scrollOffset}");
                var on = d.buttons.First(b => b.enabledSelf && b.Q<Label>("Title").text == "BARRACKS").worldBound.center; var off = d.buttons.First(b => !b.enabledSelf && b.Q<Label>("Title").text == "GOLD MINE").worldBound.center;
                Mouse(d, "click", on, 0); Mouse(d, "click+6", on, -6); Mouse(d, "drag enabled", on, -300); Mouse(d, "drag disabled", off, -300); Mouse(d, "drag gap", new Vector2(off.x, off.y + 276), -300); Mouse(d, "click after", on, 0);
                Finger(d, "tap", on, 0); Finger(d, "drag enabled", on, -300); Finger(d, "drag disabled", off, -300); Finger(d, "drag gap", new Vector2(off.x, off.y + 276), -300);
                d.sv.scrollOffset = Vector2.zero;
                Send(d, WheelEvent.GetPooled(new Event { type = EventType.ScrollWheel, mousePosition = on, delta = new Vector2(0, 3) })); log.AppendLine("wheel: offset=" + d.sv.scrollOffset.x);
                Done();
            }
        }
        catch (Exception e) { log.AppendLine(e.ToString()); Done(); }
    }
    static void Done()
    {
        EditorApplication.update -= Tick;
        foreach (var d in docs) { UnityEngine.Object.DestroyImmediate(d.go); UnityEngine.Object.DestroyImmediate(d.ps); UnityEngine.Object.DestroyImmediate(d.rt); }
        File.WriteAllText(Out + "check.txt", log.ToString());
    }
}
#endif
