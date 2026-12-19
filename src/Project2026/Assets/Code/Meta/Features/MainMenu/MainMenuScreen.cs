using Code.Game.Features.Audio;
using Code.Game.StaticData.Configs;
using Code.Meta.UI.Common;
using Code.Game.Common.Cameras;
using Code.Game.Common.UI;
using Code.Game.Common.UI.Transition;
using Code.Infrastructure.Loading;
using Cysharp.Threading.Tasks;
using System;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using UnityEngine.UIElements;
using VContainer;

namespace Code.Meta.UI.MainMenu
{
    public class MainMenuScreen : MonoBehaviour
    {
        [SerializeField] private string _gameSceneName = "Game";
        [SerializeField] private string _homeScreenSceneName = "HomeScreen";
        [SerializeField] private string _townSceneName = "Town";
        [Space]
        [SerializeField] private UIDocument _mainMenuDoc;
        [SerializeField] private LevelSelectMenu _levelSelectMenu;
        [Space]
        [SerializeField] private InputActionMap _pressAnyBtn;
        [Space]
        [SerializeField] private MenuBackdropSettings _backdropSettings = new();

        private VisualElement _canvas;
        private VisualElement _mainMenu;
        private VisualElement _intro;
        private IVisualElementScheduledItem _introBlink;
        private MenuBackdrop _backdrop;
        private CrestFlagWave _introFlags;
        private CrestFlagWave _menuFlags;
        private bool _introDone;
        private bool _levelSelectOpen;
        private bool _canvasShown = true;

        private Button _quickMatchButton;
        private Button _exitButton;
        private Button _townButton;

        private ISceneLoader _sceneLoader;
        private ICameraService _cameraService;
        private TransitionScreen _transitionScreen;
        private UIService _uIService;

        public IObserver<InputControl> OnAnyButton { get; private set; }

        [Inject]
        private void Construct(ISceneLoader sceneLoader, ICameraService cameraService, TransitionScreen transitionScreen, UIService uIService)
        {
            _sceneLoader = sceneLoader;
            _transitionScreen = transitionScreen;
            _uIService = uIService;
            _cameraService = cameraService;
        }

        private void Awake()
        {
            var root = _mainMenuDoc.rootVisualElement;
            UiClickSound.Attach(root);

            _canvas = root.Q<VisualElement>("MainMenuCanvas");

            // Animated background over the static picture (which stays as the fallback).
            _backdrop = new MenuBackdrop();
            _canvas.Insert(0, _backdrop);
            _backdrop.SetSettings(_backdropSettings);

            _intro = root.Q<VisualElement>("Intro");

            // USS has no keyframes: ping-pong the dim class, the label's opacity transition does the fade.
            var introLabel = _intro.Q<Label>("IntroLabel");
            _introBlink = introLabel.schedule
                .Execute(() => introLabel.ToggleInClassList("main-menu-intro__label--dim"))
                .Every(700);

            _mainMenu = root.Q<VisualElement>("MainMenu");

            _introFlags = new CrestFlagWave(_intro.Q(className: "crest"));
            _menuFlags = new CrestFlagWave(_mainMenu.Q(className: "crest"));
            UpdateAnimation();

            _quickMatchButton = root.Q<Button>("QuickPlayButton");
            _quickMatchButton.clickable.clicked += OpenLevelSelect;

            _townButton = root.Q<Button>("TownButton");
            _townButton.clickable.clicked += EnterTown;

            _exitButton = root.Q<Button>("ExitButton");
            _exitButton.clickable.clicked += Exit;

            if (_levelSelectMenu != null)
            {
                _levelSelectMenu.LevelChosen += OnLevelChosen;
                _levelSelectMenu.BackRequested += CloseLevelSelect;
            }

            _uIService.Hide(_mainMenu).Forget();

            _pressAnyBtn.actionTriggered += OnAnyButtonPress;
            _pressAnyBtn.Enable();
        }

        private void Start()
        {
            SceneManager.activeSceneChanged += OnActiveSceneChanged;

            // Town is loaded next to the menu: the music follows the visible screen, not scene initialization.
            AudioRequests.Music(MusicId.Menu);

            _transitionScreen.Hide().Forget();
        }

        private void OnActiveSceneChanged(Scene arg0, Scene arg1)
        {
            if (!SceneManager.GetActiveScene().name.Equals(_homeScreenSceneName))
            {
                _uIService.Hide(_canvas).Forget();
                _canvasShown = false;
                UpdateAnimation();

                return;
            }

            _uIService.Show(_canvas).Forget();
            _canvasShown = true;
            UpdateAnimation();
            _transitionScreen.Hide().Forget();
        }

        private async void EnterTown()
        {
            await _transitionScreen.Show();

            try
            {
                _cameraService.SetActiveTownCamera();
                AudioRequests.Music(MusicId.Town);

                var townScene = SceneManager.GetSceneByName(_townSceneName);

                if (!townScene.IsValid() || !townScene.isLoaded)
                    await _sceneLoader.Load(_townSceneName, LoadSceneMode.Additive, default, true);
                else
                    SceneManager.SetActiveScene(townScene);

                _uIService.Hide(_canvas).Forget();
                _canvasShown = false;
                UpdateAnimation();
            }
            finally
            {
                _transitionScreen.Hide().Forget();
            }
        }

        private void OnAnyButtonPress(InputAction.CallbackContext context)
        {
            if (context.canceled)
            {
                _pressAnyBtn.Disable();
                _pressAnyBtn.actionTriggered -= OnAnyButtonPress;

                _introBlink?.Pause();
                _introDone = true;
                UpdateAnimation();

                _uIService.Hide(_intro).AsTask();
                _uIService.Show(_mainMenu).AsTask();
            }
        }

        private void OpenLevelSelect()
        {
            _uIService.Hide(_mainMenu).Forget();
            _levelSelectOpen = true;
            UpdateAnimation();
            _levelSelectMenu?.Open();
        }

        private void CloseLevelSelect()
        {
            _levelSelectMenu?.Close();
            _levelSelectOpen = false;
            UpdateAnimation();
            _uIService.Show(_mainMenu).Forget();
        }

        // LevelNodeChooseSystem has already validated the node, stored it in SelectedLevel and closed the map.
        private void OnLevelChosen(string levelNodeId) => StartGame();

        private async void StartGame()
        {
            await _transitionScreen.Show();
            await _sceneLoader.Load(_gameSceneName, LoadSceneMode.Additive, default, true);

            _sceneLoader.UnLoad(_homeScreenSceneName).Forget();
        }

        // The backdrop and the flags only animate while they can be seen: not under the level map, not in town.
        private void UpdateAnimation()
        {
            var backdrop = _canvasShown && !_levelSelectOpen;
            _backdrop?.SetRunning(backdrop);
            _introFlags?.SetRunning(backdrop && !_introDone);
            _menuFlags?.SetRunning(backdrop && _introDone);
        }

        private void Exit()
        {
            Application.Quit();
        }

        private void OnDestroy()
        {
            _quickMatchButton.clickable.clicked -= OpenLevelSelect;
            _townButton.clickable.clicked -= EnterTown;
            _exitButton.clickable.clicked -= Exit;

            if (_levelSelectMenu != null)
            {
                _levelSelectMenu.LevelChosen -= OnLevelChosen;
                _levelSelectMenu.BackRequested -= CloseLevelSelect;
            }

            SceneManager.activeSceneChanged -= OnActiveSceneChanged;

            _introFlags?.SetRunning(false);
            _menuFlags?.SetRunning(false);
            _backdrop?.Dispose();
        }
    }
}
