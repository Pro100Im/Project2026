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

        [SerializeField] private SpriteRenderer _ring;
        [SerializeField] private SpriteRenderer _star;
        [SerializeField] private SpriteRenderer _cast;
        [SerializeField] private Sprite[] _castFrames;
        [SerializeField] private float _castScale = 1.25f;

        public int CastFrameCount => _castFrames.Length;

        private void Awake()
        {
            var entity = CreateMetaEntity.Empty();
            entity.AddAbilityAimView(this);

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

            var cast = _castScale * scale;
            _cast.transform.localScale = new Vector3(cast, cast, 1f);
            _cast.sprite = _castFrames[castFrame];

            var color = new Color(1f, 1f, 1f, alpha);
            _ring.color = color;
            _star.color = color;
            _cast.color = color;
        }

        public void Hide() => SetVisible(false);

        private void SetVisible(bool visible)
        {
            _ring.enabled = visible;
            _star.enabled = visible;
            _cast.enabled = visible;
        }
    }
}
