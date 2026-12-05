using Code.Game.Common.Cameras;
using Settings.Input;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Code.Game.Input.Service
{
    public class InputService : IInputService
    {
        private readonly ICameraService _cameraService;
        private readonly NewInputSystemApi _newInputSystemApi;

        // HUD shortcuts, looked up by name once.
        private readonly InputAction _startWave;
        private readonly InputAction _toggleSpeed;
        private readonly InputAction[] _unitSlots;
        private readonly InputAction[] _abilitySlots;

        public InputService(ICameraService cameraService)
        {
            _newInputSystemApi = new NewInputSystemApi();
            _cameraService = cameraService;

            _startWave = FindPlayerAction("StartWave");
            _toggleSpeed = FindPlayerAction("ToggleSpeed");
            _unitSlots = new[] { FindPlayerAction("UnitSlot1"), FindPlayerAction("UnitSlot2"), FindPlayerAction("UnitSlot3") };
            _abilitySlots = new[] { FindPlayerAction("AbilitySlot1"), FindPlayerAction("AbilitySlot2"), FindPlayerAction("AbilitySlot3") };
        }

        private InputAction FindPlayerAction(string name) =>
            _newInputSystemApi.asset.FindAction("Player/" + name, throwIfNotFound: true);

        public bool WasClicked() => _newInputSystemApi.Player.PointClick.WasPerformedThisFrame();
        public bool WasCancelClicked() => _newInputSystemApi.Player.Cancel.WasPerformedThisFrame();
        public bool WasPauseClicked() => _newInputSystemApi.Player.Pause.WasPerformedThisFrame();
        public bool WasStartWavePressed() => _startWave.WasPerformedThisFrame();
        public bool WasSpeedPressed() => _toggleSpeed.WasPerformedThisFrame();

        public bool WasUnitSlotPressed(int slot) =>
            (uint)slot < (uint)_unitSlots.Length && _unitSlots[slot].WasPerformedThisFrame();

        public bool WasAbilitySlotPressed(int slot) =>
            (uint)slot < (uint)_abilitySlots.Length && _abilitySlots[slot].WasPerformedThisFrame();

        public Vector2 GetPointer() => _newInputSystemApi.Player.Point.ReadValue<Vector2>();

        public Vector2 GetWorldPointer()
        {
            if(Mouse.current == null || _cameraService.GetCamera() == null)
                return Vector2.zero;

            return _cameraService.GetCamera().ScreenToWorldPoint(GetPointer());
        }

        public Vector2 GetScreenPointer(Vector3 pos)
        {
            if (Mouse.current == null || _cameraService.GetCamera() == null)
                return Vector2.zero;

            return _cameraService.GetCamera().WorldToScreenPoint(pos);
        }

        public void EnableInput() => _newInputSystemApi.Player.Enable();
        public void DisableInput() => _newInputSystemApi.Player.Disable();
    }
}
