using Code.Infrastructure.View.Registrars;
using UnityEngine;

namespace Code.Game.Features.Damage.Registrars
{
    /// <summary>
    /// Passive view: scales a splash hit effect so its art matches the gameplay AreaRadius.
    /// Particle systems on the prefab must use Scaling Mode = Hierarchy.
    /// </summary>
    public class AreaRadiusScaleRegistrar : EntityComponentRegistrar
    {
        [Tooltip("Radius of the effect art at scale 1, in world units. Calibrate with the yellow gizmo.")]
        [SerializeField] private float _visualRadius = 0.5f;

        private Vector3 _baseScale;
        private bool _hasBaseScale;

        public override void RegisterComponents()
        {
            if (!_hasBaseScale)
            {
                _baseScale = transform.localScale;
                _hasBaseScale = true;
            }

            var scale = Entity.hasAreaRadius && _visualRadius > 0f
                ? Entity.areaRadius.Value / _visualRadius
                : 1f;

            transform.localScale = _baseScale * scale;
        }

        public override void UnregisterComponents()
        {
            if (_hasBaseScale)
                transform.localScale = _baseScale;
        }

#if UNITY_EDITOR
        private void OnDrawGizmosSelected()
        {
            // In the prefab this shows _visualRadius; at runtime it shows the applied (gameplay) radius.
            var baseX = _hasBaseScale && _baseScale.x != 0f ? _baseScale.x : transform.localScale.x;
            var radius = baseX != 0f ? _visualRadius * transform.localScale.x / baseX : _visualRadius;

            UnityEditor.Handles.color = Color.yellow;
            UnityEditor.Handles.DrawWireDisc(transform.position, Vector3.forward, radius);
        }
#endif
    }
}
