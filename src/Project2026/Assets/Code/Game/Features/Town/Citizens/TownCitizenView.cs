using UnityEngine;

namespace Code.Game.Features.Town.Citizens
{
    public class TownCitizenView : MonoBehaviour
    {
        [SerializeField] private SpriteRenderer _renderer;

        // The root stands at the feet; sprites are sorted by the renderer's own position, which is higher.
        public float SortHeight => _renderer.transform.localPosition.y;

        public void SetPosition(Vector2 position) => transform.position = position;

        public void SetVisible(bool visible)
        {
            if (_renderer.enabled != visible)
                _renderer.enabled = visible;
        }

        public void SetFrame(Sprite frame, bool facingLeft)
        {
            if (_renderer.sprite != frame)
                _renderer.sprite = frame;

            if (_renderer.flipX != facingLeft)
                _renderer.flipX = facingLeft;
        }
    }
}
