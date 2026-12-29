using Code.Game.Common.Entity;
using UnityEngine;

namespace Code.Game.Features.Ability.Views
{
    /// <summary>
    /// Spell aiming marker: a magic circle of the spell's radius with a wand tapping a book in the centre.
    /// Passive: AbilityTargetingPreviewSystem decides everything and calls Apply every frame.
    /// </summary>
    public class AbilityAimView : MonoBehaviour
    {
        // Radius of the rim of the ring sprite in world units at scale 1 (80 px at 100 px per unit).
        private const float RimRadius = 0.8f;
        private const int OverUnitsOrder = 19998; // right under the wand and the book

        [SerializeField] private SpriteRenderer _ring;
        [SerializeField] private SpriteRenderer _star;
        [SerializeField] private SpriteRenderer _cast;
        [SerializeField] private Sprite[] _castFrames;
        // Stars that drift off the ring; all of them exist in the prefab, nothing is created at run time.
        [SerializeField] private SpriteRenderer[] _sparks;
        [Tooltip("Crystals of a wall spell, one per cell, shown where they would grow.")]
        [SerializeField] private SpriteRenderer[] _ghosts;
        [SerializeField, Range(0f, 1f)] private float _ghostOpacity = 0.55f;
        [Tooltip("Smallest spell radius the wand and the book keep their full size at, world units.")]
        [SerializeField] private float _fullCastRadius = 0.8f;
        [SerializeField] private float _castScale = 1.25f;
        [SerializeField, Range(0f, 1f)] private float _circleOpacity = 0.6f;
        [SerializeField, Range(0f, 1f)] private float _castOpacity = 0.85f;

        private int _ringOrder;
        private int _starOrder;

        public int CastFrameCount => _castFrames.Length;
        public int SparkCount => _sparks.Length;
        public int GhostCount => _ghosts.Length;

        private void Awake()
        {
            var entity = CreateMetaEntity.Empty();
            entity.AddAbilityAimView(this);

            _ringOrder = _ring.sortingOrder;
            _starOrder = _star.sortingOrder;

            Hide();
        }

        /// <param name="radius">World radius of the spell area.</param>
        /// <param name="scale">Appear scale and pulse, 1 = full size.</param>
        public void Apply(Vector3 position, float radius, float scale, float alpha, float ringAngle, float starAngle, int castFrame)
        {
            if (!_ring.enabled)
                SetVisible(true);

            transform.position = position;

            var circle = radius / RimRadius * scale;
            var circleScale = new Vector3(circle, circle, 1f);

            _ring.transform.localScale = circleScale;
            _ring.transform.localRotation = Quaternion.Euler(0f, 0f, ringAngle);
            _star.transform.localScale = circleScale;
            _star.transform.localRotation = Quaternion.Euler(0f, 0f, starAngle);

            var cast = _castScale * scale * Mathf.Min(1f, radius / _fullCastRadius);
            _cast.transform.localScale = new Vector3(cast, cast, 1f);
            _cast.sprite = _castFrames[castFrame];

            var circleColor = new Color(1f, 1f, 1f, alpha * _circleOpacity);
            _ring.color = circleColor;
            _star.color = circleColor;
            _cast.color = new Color(1f, 1f, 1f, alpha * _castOpacity);
        }

        /// <param name="offset">From the centre of the marker, world units.</param>
        public void SetSpark(int index, Vector2 offset, float scale, float alpha)
        {
            var spark = _sparks[index];

            spark.transform.localPosition = offset;
            spark.transform.localScale = new Vector3(scale, scale, 1f);
            spark.color = new Color(1f, 1f, 1f, alpha);
        }

        /// <param name="position">World position of the cell.</param>
        public void ShowGhost(int index, Vector2 position, float alpha)
        {
            var ghost = _ghosts[index];

            ghost.enabled = true;
            ghost.transform.position = position;
            ghost.color = new Color(1f, 1f, 1f, alpha * _ghostOpacity);
        }

        public void HideGhost(int index) => _ghosts[index].enabled = false;

        /// <summary>Draws the circle over the units instead of under them.</summary>
        public void SetOverUnits(bool over)
        {
            _ring.sortingOrder = over ? OverUnitsOrder + 1 : _ringOrder;
            _star.sortingOrder = over ? OverUnitsOrder : _starOrder;
        }

        public void Hide() => SetVisible(false);

        private void SetVisible(bool visible)
        {
            _ring.enabled = visible;
            _star.enabled = visible;
            _cast.enabled = visible;

            for (var i = 0; i < _sparks.Length; i++)
                _sparks[i].enabled = visible;

            // Shown one by one with ShowGhost.
            for (var i = 0; i < _ghosts.Length; i++)
                _ghosts[i].enabled = false;
        }
    }
}
