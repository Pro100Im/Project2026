using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Code.Meta.UI.MainMenu
{
    public readonly struct LevelMapLink
    {
        public readonly Vector2 From;
        public readonly Vector2 To;
        public readonly bool Passed;
        public readonly bool Fresh;

        public LevelMapLink(Vector2 from, Vector2 to, bool passed, bool fresh = false)
        {
            From = from;
            To = to;
            Passed = passed;
            Fresh = fresh;
        }
    }

    /// <summary>
    /// A level node on the world map: a baked plate with the level number, earned stars under it and
    /// a "LEVEL N" sticker over the level to play next. The plate follows the level's
    /// <see cref="LevelNodeShape"/>; USS picks the sprite for the shape and state.
    /// The element's pivot point (plate center) is <see cref="Anchor"/> from its top-left corner.
    /// </summary>
    public sealed class LevelMapMarker : VisualElement
    {
        public const float BadgeSize = 128f;

        public static readonly Vector2 Anchor = new(BadgeSize * 0.5f, BadgeSize * 0.5f);

        private const string LockedClass = "level-marker--locked";
        private const string AvailableClass = "level-marker--available";
        private const string CompletedClass = "level-marker--completed";
        private const string TagPrefix = "LEVEL ";

        // Indexed by LevelNodeShape.
        private static readonly string[] ShapeClasses =
        {
            "level-marker--circle",
            "level-marker--diamond",
            "level-marker--polygon"
        };

        private readonly LevelMapStar[] _stars = new LevelMapStar[3];
        private readonly VisualElement _badge;
        private readonly Label _title;
        private readonly Label _tagLabel;
        private string _shownTitle;
        private int _shape = -1;

        public LevelMapMarker(Action onClick)
        {
            AddToClassList("level-marker");

            Add(Part("level-marker__glow"));

            _badge = Part("level-marker__badge");
            Add(_badge);

            _badge.Add(Part("level-marker__frame"));

            _title = new Label { pickingMode = PickingMode.Ignore };
            _title.AddToClassList("commonText");
            _title.AddToClassList("level-marker__title");
            _badge.Add(_title);

            _badge.Add(Part("level-marker__lock"));

            var stars = Part("level-marker__stars");
            Add(stars);

            for (var i = 0; i < _stars.Length; i++)
            {
                _stars[i] = new LevelMapStar();
                _stars[i].AddToClassList("level-marker__star");
                stars.Add(_stars[i]);
            }

            var tag = Part("level-marker__tag");
            var tagChrome = Part("chrome");
            tagChrome.AddToClassList("level-marker__tag-chrome");
            tag.Add(tagChrome);

            _tagLabel = new Label { pickingMode = PickingMode.Ignore };
            _tagLabel.AddToClassList("paperText");
            _tagLabel.AddToClassList("level-marker__tag-label");
            tag.Add(_tagLabel);
            Add(tag);

            this.AddManipulator(new Clickable(onClick));

            // Pops and shakes pivot on the plate center, not the element center.
            style.transformOrigin = new TransformOrigin(Anchor.x, Anchor.y);
            SetShape(LevelNodeShape.Circle);
        }

        private static VisualElement Part(string className)
        {
            var part = new VisualElement { pickingMode = PickingMode.Ignore };
            part.AddToClassList(className);
            return part;
        }

        public void SetShape(LevelNodeShape shape)
        {
            var index = Mathf.Clamp((int)shape, 0, ShapeClasses.Length - 1);

            if (_shape == index)
                return;

            if (_shape >= 0)
                RemoveFromClassList(ShapeClasses[_shape]);

            AddToClassList(ShapeClasses[index]);
            _shape = index;
        }

        /// <summary>Reveal animation: 0 = invisible and small, 1 = normal.</summary>
        public void SetAppear(float opacity, float scale)
        {
            style.opacity = opacity;
            style.scale = new Scale(new Vector2(scale, scale));
        }

        /// <summary>Unlock animation: the badge wobbles.</summary>
        public void SetShake(float degrees) => _badge.style.rotate = new Rotate(new Angle(degrees, AngleUnit.Degree));

        /// <summary>Blocks clicks while an animation is playing; <see cref="Set"/> restores it.</summary>
        public void SetAnimating() => pickingMode = PickingMode.Ignore;

        public void Set(string title, LevelNodeState state, int stars)
        {
            // Set runs on every map refresh; the sticker text is rebuilt only when the title changes.
            if (!ReferenceEquals(title, _shownTitle))
            {
                _shownTitle = title;
                _title.text = title;
                _tagLabel.text = string.IsNullOrEmpty(title) ? string.Empty : TagPrefix + title.ToUpperInvariant();
            }

            style.display = state == LevelNodeState.Hidden ? DisplayStyle.None : DisplayStyle.Flex;

            // The next level is shown but can't be picked until a road to it is open.
            var locked = state == LevelNodeState.Locked;
            var completed = state == LevelNodeState.Completed;
            pickingMode = locked ? PickingMode.Ignore : PickingMode.Position;
            EnableInClassList(LockedClass, locked);
            EnableInClassList(AvailableClass, state == LevelNodeState.Available);
            EnableInClassList(CompletedClass, completed);

            for (var i = 0; i < _stars.Length; i++)
            {
                _stars[i].style.visibility = completed ? Visibility.Visible : Visibility.Hidden;
                _stars[i].SetFilled(i < stars);
            }
        }

        public void PlaceAt(Vector2 point)
        {
            style.left = point.x - Anchor.x;
            style.top = point.y - Anchor.y;
        }
    }

    /// <summary>Five-point star with an ink outline, gold when earned and slate when not.</summary>
    public sealed class LevelMapStar : VisualElement
    {
        private static readonly Color Filled = new Color32(0xe3, 0xb8, 0x3c, 0xff);
        private static readonly Color FilledShine = new Color32(0xf8, 0xe9, 0xa6, 0xff);
        private static readonly Color Empty = new Color32(0x3d, 0x46, 0x58, 0xff);
        private static readonly Color EmptyShine = new Color32(0x56, 0x60, 0x74, 0xff);
        private static readonly Color Ink = new Color32(0x1c, 0x23, 0x38, 0xff);

        // The mockup's star, drawn on a 64x64 grid.
        private const float Grid = 64f;

        private static readonly Vector2[] Points =
        {
            new(32f, 5f), new(40.5f, 22.5f), new(59.5f, 25.2f), new(45.7f, 38.6f), new(49f, 57.6f),
            new(32f, 48.5f), new(15f, 57.6f), new(18.3f, 38.6f), new(4.5f, 25.2f), new(23.5f, 22.5f)
        };

        private static readonly Vector2 ShineFrom = new(30f, 15f);
        private static readonly Vector2 ShineTo = new(26f, 24f);

        private bool _filled = true;

        public LevelMapStar()
        {
            pickingMode = PickingMode.Ignore;
            generateVisualContent += Draw;
        }

        public void SetFilled(bool filled)
        {
            if (_filled == filled)
                return;

            _filled = filled;
            MarkDirtyRepaint();
        }

        private void Draw(MeshGenerationContext context)
        {
            var r = contentRect;
            var k = Mathf.Min(r.width, r.height) / Grid;

            if (float.IsNaN(k) || k <= 0f)
                return;

            var origin = r.center - Vector2.one * (Grid * 0.5f * k);
            var p = context.painter2D;

            p.BeginPath();
            p.MoveTo(origin + Points[0] * k);

            for (var i = 1; i < Points.Length; i++)
                p.LineTo(origin + Points[i] * k);

            p.ClosePath();
            p.fillColor = _filled ? Filled : Empty;
            p.Fill();
            p.lineJoin = LineJoin.Round;
            p.strokeColor = Ink;
            p.lineWidth = 5f * k;
            p.Stroke();

            p.BeginPath();
            p.MoveTo(origin + ShineFrom * k);
            p.LineTo(origin + ShineTo * k);
            p.lineCap = LineCap.Round;
            p.strokeColor = _filled ? FilledShine : EmptyShine;
            p.lineWidth = 4f * k;
            p.Stroke();
        }
    }

    /// <summary>Roads between nodes: a slightly curved trail of round dots, or a solid bar (Solid).</summary>
    public sealed class LevelMapRoads : VisualElement
    {
        public const float DefaultBend = 0.18f;

        // Distance between dots along the road; the dot's radius includes its ink outline.
        private const float Step = 36f;
        private const float Radius = 8f;
        private const float Outline = 4f;
        private const float BarWidth = 16f;
        private const int BarSegments = 12;

        /// <summary>Sideways bend of a road, fraction of its length.</summary>
        public float Bend = DefaultBend;

        /// <summary>Draw each road as one outlined bar instead of dots (research tree).</summary>
        public bool Solid;
        public Color Passed = new Color32(0xe6, 0xd7, 0xa8, 0xff);
        public Color Ahead = new Color32(0x56, 0x60, 0x74, 0xff);
        public Color Ink = new Color32(0x1c, 0x23, 0x38, 0xff);

        private readonly List<LevelMapLink> _links = new(96);
        private readonly List<float> _progress = new(96);

        public LevelMapRoads()
        {
            pickingMode = PickingMode.Ignore;
            // Fills its parent; set here so the element works in any screen without extra USS.
            style.position = Position.Absolute;
            style.left = 0f;
            style.top = 0f;
            style.right = 0f;
            style.bottom = 0f;
            generateVisualContent += Draw;
        }

        public void Set(List<LevelMapLink> links)
        {
            _links.Clear();
            _links.AddRange(links);
            _progress.Clear();

            for (var i = 0; i < links.Count; i++)
                _progress.Add(1f);

            MarkDirtyRepaint();
        }

        /// <summary>How much of a road is drawn, from its start (0..1). Used to draw a new road in.</summary>
        public void SetProgress(int index, float progress)
        {
            if (index < 0 || index >= _progress.Count)
                return;

            _progress[index] = Mathf.Clamp01(progress);
            MarkDirtyRepaint();
        }

        private void Draw(MeshGenerationContext context)
        {
            var p = context.painter2D;
            p.lineWidth = Outline;
            p.strokeColor = Ink;

            for (var i = 0; i < _links.Count; i++)
            {
                var link = _links[i];
                var progress = _progress[i];

                if (progress <= 0f)
                    continue;

                if (Solid)
                {
                    DrawBar(p, link, progress);
                    continue;
                }

                // Dots sit at fixed places on the curve, so they stay put while the road grows.
                var count = Mathf.RoundToInt(Vector2.Distance(link.From, link.To) / Step);
                p.fillColor = link.Passed ? Passed : Ahead;

                for (var k = 1; k < count; k++)
                {
                    var t = (float)k / count;

                    if (t > progress)
                        break;

                    p.BeginPath();
                    p.Arc(Point(link.From, link.To, t, Bend), Radius - Outline * 0.5f, 0f, 360f);
                    p.ClosePath();
                    p.Fill();
                    p.Stroke();
                }
            }
        }

        // Ink underneath, colour on top; the outline goes back to the dots' width afterwards.
        private void DrawBar(Painter2D p, LevelMapLink link, float progress)
        {
            p.lineCap = LineCap.Round;
            p.lineJoin = LineJoin.Round;

            for (var pass = 0; pass < 2; pass++)
            {
                p.strokeColor = pass == 0 ? Ink : link.Passed ? Passed : Ahead;
                p.lineWidth = pass == 0 ? BarWidth : BarWidth - Outline * 2f;
                p.BeginPath();
                p.MoveTo(link.From);

                for (var k = 1; k <= BarSegments; k++)
                    p.LineTo(Point(link.From, link.To, progress * k / BarSegments, Bend));

                p.Stroke();
            }

            p.lineWidth = Outline;
            p.strokeColor = Ink;
        }

        /// <summary>A point on the road curve: quadratic, bent sideways, always to the same side for a given direction.</summary>
        public static Vector2 Point(Vector2 from, Vector2 to, float t, float bend = DefaultBend)
        {
            var delta = to - from;
            var normal = new Vector2(-delta.y, delta.x).normalized;
            var control = (from + to) * 0.5f + normal * delta.magnitude * bend;
            var u = 1f - t;
            return u * u * from + 2f * u * t * control + t * t * to;
        }
    }

    /// <summary>
    /// Map backdrop. Uses the configured sprite, or paints a parchment placeholder with a few hills.
    /// </summary>
    public sealed class LevelMapBackdrop : VisualElement
    {
        private static readonly Color Parchment = new(0.86f, 0.75f, 0.53f);
        private static readonly Color Edge = new(0.45f, 0.32f, 0.18f);
        private static readonly Color Ink = new(0.48f, 0.36f, 0.22f, 0.35f);

        private bool _placeholder = true;

        public LevelMapBackdrop()
        {
            pickingMode = PickingMode.Ignore;
            AddToClassList("level-map-backdrop");
            // Fills its parent; set here so the element works in any screen without extra USS.
            style.position = Position.Absolute;
            style.left = 0f;
            style.top = 0f;
            style.right = 0f;
            style.bottom = 0f;
            generateVisualContent += Draw;
        }

        public void SetSprite(Sprite sprite)
        {
            _placeholder = sprite == null;
            style.backgroundImage = sprite != null ? new StyleBackground(sprite) : new StyleBackground(StyleKeyword.None);
            MarkDirtyRepaint();
        }

        private void Draw(MeshGenerationContext context)
        {
            if (!_placeholder)
                return;

            var p = context.painter2D;
            var r = contentRect;

            if (r.width <= 0f || r.height <= 0f)
                return;

            p.fillColor = Parchment;
            p.BeginPath();
            p.MoveTo(new Vector2(r.xMin, r.yMin));
            p.LineTo(new Vector2(r.xMax, r.yMin));
            p.LineTo(new Vector2(r.xMax, r.yMax));
            p.LineTo(new Vector2(r.xMin, r.yMax));
            p.ClosePath();
            p.Fill();

            // Hand-drawn style hills, deterministic so the map does not change between openings.
            var random = new System.Random(2026);
            p.strokeColor = Ink;
            p.lineWidth = 3f;
            p.lineJoin = LineJoin.Round;
            var count = Mathf.RoundToInt(r.width * r.height / 40000f);

            for (var i = 0; i < count; i++)
            {
                var x = (float)random.NextDouble() * r.width;
                var y = (float)random.NextDouble() * r.height;
                var size = 18f + (float)random.NextDouble() * 26f;

                p.BeginPath();
                p.MoveTo(new Vector2(x - size, y));
                p.LineTo(new Vector2(x - size * 0.2f, y - size * 0.9f));
                p.LineTo(new Vector2(x + size * 0.15f, y - size * 0.45f));
                p.LineTo(new Vector2(x + size * 0.45f, y - size * 0.7f));
                p.LineTo(new Vector2(x + size, y));
                p.Stroke();
            }

            // Darkened edges.
            p.lineWidth = 18f;

            for (var i = 0; i < 4; i++)
            {
                var inset = 9f + i * 16f;
                p.strokeColor = new Color(Edge.r, Edge.g, Edge.b, 0.45f - i * 0.1f);
                p.BeginPath();
                p.MoveTo(new Vector2(r.xMin + inset, r.yMin + inset));
                p.LineTo(new Vector2(r.xMax - inset, r.yMin + inset));
                p.LineTo(new Vector2(r.xMax - inset, r.yMax - inset));
                p.LineTo(new Vector2(r.xMin + inset, r.yMax - inset));
                p.ClosePath();
                p.Stroke();
            }
        }
    }
}
