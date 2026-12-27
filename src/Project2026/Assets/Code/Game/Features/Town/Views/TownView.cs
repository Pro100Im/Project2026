using System;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Town.Views
{
    public class TownView : MonoBehaviour
    {
        [SerializeField] private SpriteRenderer[] _views;
        [SerializeField] private TownViewData[] _viewsData;

        // The static sprites; a renderer may show a frame of an animation instead.
        private Sprite[] _rest;

        public IReadOnlyList<SpriteRenderer> Renderers => _views;

        private Sprite[] Rest
        {
            get
            {
                if (_rest != null)
                    return _rest;

                _rest = new Sprite[_views.Length];

                for (var i = 0; i < _views.Length; i++)
                    _rest[i] = _views[i].sprite;

                return _rest;
            }
        }

        public Sprite GetRest(int index) => Rest[index];

        public void SetViews(int level)
        {
            if (level < 0 || level >= _viewsData.Length)
                return;

            var sprites = _viewsData[level].Sprites;
            var count = Mathf.Min(_views.Length, sprites.Length);

            for (var i = 0; i < count; i++)
            {
                Rest[i] = sprites[i];
                _views[i].sprite = sprites[i];
            }
        }

        public void SetViews(int level, List<Transform> changed)
        {
            if (level < 0 || level >= _viewsData.Length)
                return;

            var sprites = _viewsData[level].Sprites;
            var count = Mathf.Min(_views.Length, sprites.Length);

            for (var i = 0; i < count; i++)
            {
                var view = _views[i];
                var sprite = sprites[i];

                var isChanged = Rest[i] != sprite;

                Rest[i] = sprite;
                view.sprite = sprite;

                if (!isChanged)
                    continue;

                changed.Add(view.transform);
            }
        }

        public void SetFrame(Sprite frame)
        {
            if (_views.Length > 0)
                SetFrame(0, frame);
        }

        public void SetFrame(int index, Sprite frame)
        {
            var view = _views[index];

            if (view.sprite != frame)
                view.sprite = frame;
        }
    }

    [Serializable]
    public class TownViewData
    {
        [field: SerializeField] public Sprite[] Sprites { get; private set; }
    }
}
