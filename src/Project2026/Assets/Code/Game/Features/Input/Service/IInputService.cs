using UnityEngine;

namespace Code.Game.Input.Service
{
    public interface IInputService
    {
        public void EnableInput();
        public void DisableInput();

        public bool WasClicked();
        public bool WasCancelClicked();
        public bool WasPauseClicked();
        public bool WasStartWavePressed();
        public bool WasSpeedPressed();
        public bool WasUnitSlotPressed(int slot);
        public bool WasAbilitySlotPressed(int slot);

        public Vector2 GetPointer();
        public Vector2 GetWorldPointer();
        public Vector2 GetScreenPointer(Vector3 pos);
    }
}
