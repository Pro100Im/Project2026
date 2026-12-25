using Code.Meta.UI.Common;
using Code.Game.Common.Entity;
using Code.Game.Common.UI;
using Code.Game.Common.UI.Transition;
using Cysharp.Threading.Tasks;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UIElements;
using VContainer;

namespace Code.Meta.Features.Game
{
    // The battle HUD's document. It draws what the systems tell it and turns clicks into request entities.
    public class GameScreen : MonoBehaviour
    {
        private const string EarlyClass = "hud-next-wave--early";
        private const string SpeedActiveClass = "hud-round-button--active";
        private const string ProgressMarkClass = "hud-progress__mark";
        private const string StartText = "NEXT WAVE";
        private const string EarlyStartText = "EARLY START";

        [SerializeField] private string _gameSceneName = "Game";
        [SerializeField] private UIDocument _gameScreenDoc;

        private UIService _uIService;
        private TransitionScreen _transitionScreen;

        private VisualElement _root;
        private VisualElement _canvas;

        private Button _startWaveButton;
        private Button _menuButton;
        private Button _speedButton;
        private Label _levelTitle;
        private Label _waveCallTitle;
        private Label _waveCallAction;
        private Label _waveBonusValue;
        private Label _waveEnemiesRemaining;
        private VisualElement _waveProgressFill;
        private VisualElement _waveProgressMarks;

        private string _displayedLevelTitle;
        private int _displayedWave;
        private int _displayedTotal;
        private int _displayedCalled = -1;
        private int _displayedRemaining = -1;
        private int _displayedBonus;
        private bool _displayedCanCall = true;
        private bool _displayedFast;

        [Inject]
        public void Construct(UIService uIService, TransitionScreen transitionScreen)
        {
            _uIService = uIService;
            _transitionScreen = transitionScreen;
        }

        private void Awake()
        {
            _root = _gameScreenDoc.rootVisualElement;
            UiClickSound.Attach(_root);

            _canvas = _root.Q<VisualElement>("GameScreenCanvas");
            _startWaveButton = _root.Q<Button>("StartWaveButton");
            _menuButton = _root.Q<Button>("MenuButton");
            _speedButton = _root.Q<Button>("SpeedButton");
            _levelTitle = _root.Q<Label>("LevelTitle");
            _waveCallTitle = _root.Q<Label>("WaveCallTitle");
            _waveCallAction = _root.Q<Label>("WaveCallAction");
            _waveBonusValue = _root.Q<Label>("WaveBonusValue");
            _waveEnemiesRemaining = _root.Q<Label>("WaveEnemiesRemaining");
            _waveProgressFill = _root.Q<VisualElement>("WaveProgressFill");
            _waveProgressMarks = _root.Q<VisualElement>("WaveProgressMarks");

            _levelTitle.style.display = DisplayStyle.None;

            _startWaveButton.clickable.clicked += StartWave;
            _menuButton.clickable.clicked += PauseRequest;
            _speedButton.clickable.clicked += SpeedToggleRequest;
        }

        private void Start()
        {
            _uIService.RegisterRoot(_root);
            SceneManager.activeSceneChanged += OnActiveSceneChanged;
        }

        private void OnActiveSceneChanged(Scene arg0, Scene arg1)
        {
            if (!SceneManager.GetActiveScene().name.Equals(_gameSceneName))
            {
                _uIService.Hide(_canvas).Forget();

                return;
            }

            _uIService.Show(_canvas).Forget();
            _transitionScreen.Hide().Forget();
        }

        public VisualElement GetRoot() => _root;

        public VisualElement GetVisualElement(string name) => _root.Q<VisualElement>(name);

        public Button GetButton(string name) => _root.Q<Button>(name);
        public Image GetImage(string name) => _root.Q<Image>(name);
        public Label GetLabel(string name) => _root.Q<Label>(name);

        public void SetLevelTitle(string title)
        {
            if (ReferenceEquals(title, _displayedLevelTitle))
                return;

            _displayedLevelTitle = title;
            _levelTitle.text = title;
            _levelTitle.style.display = string.IsNullOrEmpty(title) ? DisplayStyle.None : DisplayStyle.Flex;
        }

        // called: waves already sent out, it fills the progress bar. bonus > 0 turns the button into
        // "EARLY START" with the gold it pays shown on its tag.
        public void SetWaveHud(int wave, int total, int called, int remaining, bool canCall, int bonus)
        {
            if (wave != _displayedWave || total != _displayedTotal)
            {
                _displayedWave = wave;
                _waveCallTitle.text = $"WAVE {wave}/{total}";
            }

            if (total != _displayedTotal)
            {
                _displayedTotal = total;
                _displayedCalled = -1;
                BuildProgressMarks(total);
            }

            if (called != _displayedCalled)
            {
                _displayedCalled = called;
                _waveProgressFill.style.width = Length.Percent(100f * Mathf.Clamp01((float)called / total));
                _waveProgressFill.style.visibility = called > 0 ? Visibility.Visible : Visibility.Hidden;
            }

            if (remaining != _displayedRemaining)
            {
                _displayedRemaining = remaining;
                _waveEnemiesRemaining.text = NumberStrings.Get(remaining);
            }

            if (bonus != _displayedBonus)
            {
                var early = bonus > 0;

                if (early != _displayedBonus > 0)
                {
                    _startWaveButton.EnableInClassList(EarlyClass, early);
                    _waveCallAction.text = early ? EarlyStartText : StartText;
                }

                if (early)
                    _waveBonusValue.text = NumberStrings.Get(bonus);

                _displayedBonus = bonus;
            }

            if (canCall != _displayedCanCall)
            {
                _displayedCanCall = canCall;
                _startWaveButton.SetEnabled(canCall);
            }
        }

        public void SetSpeed(bool fast)
        {
            if (fast == _displayedFast)
                return;

            _displayedFast = fast;
            _speedButton.EnableInClassList(SpeedActiveClass, fast);
        }

        // One mark between each two waves. Built once per level: the wave count does not change during it.
        private void BuildProgressMarks(int total)
        {
            _waveProgressMarks.Clear();

            for (var i = 1; i < total; i++)
            {
                var mark = new VisualElement { pickingMode = PickingMode.Ignore };
                mark.AddToClassList(ProgressMarkClass);
                mark.style.left = Length.Percent(100f * i / total);
                _waveProgressMarks.Add(mark);
            }
        }

        private void StartWave()
        {
            var entity = CreateGameEntity.Empty();

            entity.isWaveStartRequsted = true;
        }

        private void PauseRequest()
        {
            var entityClick = CreateInputEntity.Empty();
            entityClick.isPauseRequested = true;
            entityClick.isInput = true;
        }

        private void SpeedToggleRequest()
        {
            var request = CreateInputEntity.Empty();
            request.isGameSpeedToggleRequested = true;
            request.isInput = true;
        }

        private void OnDestroy()
        {
            SceneManager.activeSceneChanged -= OnActiveSceneChanged;

            _uIService?.UnregisterRoot(_root);
            _startWaveButton.clickable.clicked -= StartWave;
            _menuButton.clickable.clicked -= PauseRequest;
            _speedButton.clickable.clicked -= SpeedToggleRequest;
        }
    }
}
