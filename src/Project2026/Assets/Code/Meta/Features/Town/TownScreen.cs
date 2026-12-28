using Code.Game.Features.Audio;
using Code.Meta.UI.Common;
using Code.Game.Common.Cameras;
using Code.Game.Common.Entity;
using Code.Game.Common.UI;
using Code.Game.Common.UI.Transition;
using Cysharp.Threading.Tasks;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UIElements;
using VContainer;

public class TownScreen : MonoBehaviour
{
    [SerializeField] private string _townSceneName = "Town";
    [Space]
    [SerializeField] private UIDocument _townDoc;

    private ICameraService _cameraService;

    private TransitionScreen _transitionScreen;
    private UIService _uIService;

    private VisualElement _root;
    private VisualElement _canvas;

    private Button _exitButton;
    private Button _townButton;
    private Button _researchButton;
    private Button _equipmentButton;
    private Button _bestiaryButton;

    [Inject]
    public void Construct(TransitionScreen transitionScreen, UIService uIService, ICameraService cameraService)
    {
        _transitionScreen = transitionScreen;
        _uIService = uIService;
        _cameraService = cameraService;
    }

    private void Awake()
    {
        _root = _townDoc.rootVisualElement;
        UiClickSound.Attach(_root);

        _canvas = _root.Q<VisualElement>("TowerCanvas");
        _exitButton = _root.Q<Button>("ExitButton");
        _townButton = _root.Q<Button>("TownButton");
        _researchButton = _root.Q<Button>("ResearchButton");
        _equipmentButton = _root.Q<Button>("EquipmentButton");
        _bestiaryButton = _root.Q<Button>("BestiaryButton");

        _exitButton.clickable.clicked += ExitTown;
        _townButton.clickable.clicked += ToggleBuildMenuRequest;
        _researchButton.clickable.clicked += ToggleResearchMenuRequest;
        _equipmentButton.clickable.clicked += ToggleEquipmentMenuRequest;
        _bestiaryButton.clickable.clicked += ToggleBestiaryMenuRequest;

        _uIService.Hide(_canvas).Forget();
    }

    private void Start()
    {
        _uIService.RegisterRoot(_root);
        SceneManager.activeSceneChanged += OnActiveSceneChanged;
    }

    public VisualElement GetRoot() => _root;

    public VisualElement GetVisualElement(string name) => _root.Q<VisualElement>(name);

    public Button GetButton(string name) => _root.Q<Button>(name);
    public Image GetImage(string name) => _root.Q<Image>(name);
    public Label GetLabel(string name) => _root.Q<Label>(name);

    private void OnActiveSceneChanged(Scene arg0, Scene arg1)
    {
        if (SceneManager.GetActiveScene().name.Equals(_townSceneName))
        {
            _uIService.Show(_canvas).Forget();
            _transitionScreen.Hide().Forget();
        }
        else if(!_uIService.HasComponent(_canvas, "hide"))
        {
            _uIService.Hide(_canvas).Forget();
        }
    }

    private void ToggleBuildMenuRequest()
    {
        var request = CreateInputEntity.Empty();
        request.isTownBuildMenuToggleRequested = true;
        request.isInput = true;
    }

    private void ToggleResearchMenuRequest()
    {
        var request = CreateInputEntity.Empty();
        request.isTownResearchMenuToggleRequested = true;
        request.isInput = true;
    }

    private void ToggleEquipmentMenuRequest()
    {
        var request = CreateInputEntity.Empty();
        request.isTownEquipmentMenuToggleRequested = true;
        request.isInput = true;
    }

    private void ToggleBestiaryMenuRequest()
    {
        var request = CreateInputEntity.Empty();
        request.isTownBestiaryMenuToggleRequested = true;
        request.isInput = true;
    }

    private void CloseBestiaryMenuRequest()
    {
        var request = CreateInputEntity.Empty();
        request.isTownBestiaryMenuCloseRequested = true;
        request.isInput = true;
    }

    private void CloseResearchMenuRequest()
    {
        var request = CreateInputEntity.Empty();
        request.isTownResearchMenuCloseRequested = true;
        request.isInput = true;
    }

    private void CloseEquipmentMenuRequest()
    {
        var request = CreateInputEntity.Empty();
        request.isTownEquipmentMenuCloseRequested = true;
        request.isInput = true;
    }

    private void CloseBuildMenuRequest()
    {
        var request = CreateInputEntity.Empty();
        request.isTownBuildMenuCloseRequested = true;
        request.isInput = true;
    }

    private async void ExitTown()
    {
        CloseBuildMenuRequest();
        CloseResearchMenuRequest();
        CloseEquipmentMenuRequest();
        CloseBestiaryMenuRequest();

        await _transitionScreen.Show();

        _cameraService.SetActiveMainCamera();
        AudioRequests.Music(MusicId.Menu);

        try
        {
            for(var i = 0; i < SceneManager.sceneCount; i++)
            {
                var scene = SceneManager.GetSceneAt(i);

                if (!scene.name.Equals(_townSceneName))
                {
                    SceneManager.SetActiveScene(scene);

                    break;
                }
            }
        }
        catch
        {
            
        }
    }

    private void OnDestroy()
    {
        _uIService?.UnregisterRoot(_root);
        _exitButton.clickable.clicked -= ExitTown;
        _townButton.clickable.clicked -= ToggleBuildMenuRequest;
        if (_researchButton != null)
            _researchButton.clickable.clicked -= ToggleResearchMenuRequest;
        if (_equipmentButton != null)
            _equipmentButton.clickable.clicked -= ToggleEquipmentMenuRequest;
        if (_bestiaryButton != null)
            _bestiaryButton.clickable.clicked -= ToggleBestiaryMenuRequest;
        SceneManager.activeSceneChanged -= OnActiveSceneChanged;
    }
}
