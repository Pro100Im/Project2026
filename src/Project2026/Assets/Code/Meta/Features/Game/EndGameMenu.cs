using Code.Game.Features.Audio;
using Code.Game.Common.Cameras;
using Code.Game.Common.UI;
using Code.Game.Common.UI.Transition;
using Code.Game.StaticData.Configs;
using Code.Infrastructure.Loading;
using Code.Meta.UI.MainMenu;
using Cysharp.Threading.Tasks;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UIElements;
using VContainer;

namespace Code.Meta.Features.Game
{
    public class EndGameMenu : MonoBehaviour
    {
        [SerializeField] private string _menuSceneName = "HomeScreen";
        [SerializeField] private string _gameSceneName = "Game";
        [SerializeField] private string _townSceneName = "Town";

        private static readonly int NightLightOnId = Shader.PropertyToID("_NightLightOn");

        private GameScreen _gameScreen;
        private UIService _uIService;
        private TransitionScreen _transitionScreen;
        private ISceneLoader _sceneLoader;
        private ICameraService _cameraService;

        private VisualElement _gameOverMenu;
        private VisualElement _victoryMenu;
        private CrumblingWallsElement _defeatCrumble;

        private VisualElement _gameOverGoldReward;
        private Label _gameOverGoldRewardValue;
        private VisualElement _victoryGoldReward;
        private Label _victoryGoldRewardValue;

        // Built once; OpenVictory only fills or empties them.
        private readonly LevelMapStar[] _victoryStars = new LevelMapStar[LevelConfig.MaxStars];

        private Button _gameOverRestartButton;
        private Button _gameOverTownButton;
        private Button _gameOverExitButton;

        private Button _victoryRestartButton;
        private Button _victoryTownButton;
        private Button _victoryExitButton;

        [Inject]
        public void Construct(UIService uIService, GameScreen gameScreen, ICameraService cameraService, ISceneLoader sceneLoader, TransitionScreen transitionScreen)
        {
            _gameScreen = gameScreen;
            _uIService = uIService;
            _transitionScreen = transitionScreen;
            _sceneLoader = sceneLoader;
            _cameraService = cameraService;
        }

        private void Start()
        {
            _gameOverMenu = _gameScreen.GetVisualElement("GameOverMenu");
            _victoryMenu = _gameScreen.GetVisualElement("VictoryMenu");

            // Between the scrim and the dialog.
            _defeatCrumble = new CrumblingWallsElement { name = "Crumble" };
            var mask = _gameOverMenu.Q<VisualElement>("Mask");
            _gameOverMenu.Insert(mask != null ? _gameOverMenu.IndexOf(mask) + 1 : 0, _defeatCrumble);

            _gameOverGoldReward = _gameOverMenu.Q<VisualElement>("GoldReward");
            _gameOverGoldRewardValue = _gameOverMenu.Q<Label>("GoldRewardValue");
            _victoryGoldReward = _victoryMenu.Q<VisualElement>("GoldReward");
            _victoryGoldRewardValue = _victoryMenu.Q<Label>("GoldRewardValue");

            BuildStars(_victoryMenu.Q<VisualElement>("VictoryStars"));

            _gameOverRestartButton = _gameOverMenu.Q<Button>("RestartButton");
            _gameOverTownButton = _gameOverMenu.Q<Button>("TownButton");
            _gameOverExitButton = _gameOverMenu.Q<Button>("ExitButton");

            _victoryRestartButton = _victoryMenu.Q<Button>("RestartButton");
            _victoryTownButton = _victoryMenu.Q<Button>("TownButton");
            _victoryExitButton = _victoryMenu.Q<Button>("ExitButton");

            _gameOverRestartButton.clickable.clicked += Restart;
            _gameOverTownButton.clickable.clicked += Town;
            _gameOverExitButton.clickable.clicked += Exit;

            _victoryRestartButton.clickable.clicked += Restart;
            _victoryTownButton.clickable.clicked += Town;
            _victoryExitButton.clickable.clicked += Exit;

            SceneManager.activeSceneChanged += OnActiveSceneChanged;

            _uIService.Hide(_gameOverMenu).Forget();
            _uIService.Hide(_victoryMenu).Forget();
        }

        private async void Town()
        {
            await _transitionScreen.Show();

            try
            {
                CloseMenu();
                EndNight();

                _cameraService.SetActiveTownCamera();
                AudioRequests.Music(MusicId.Town);

                var townScene = SceneManager.GetSceneByName(_townSceneName);

                if (townScene.IsValid())
                    SceneManager.SetActiveScene(townScene);
            }
            catch
            {

            }
        }

        // The town shares the sprite shader with the battle: if the player leaves before the day has come back
        // (NightCycleSystem fades it after the battle), the night would stay on the town.
        private static void EndNight()
        {
            var session = Contexts.sharedInstance.game
                .GetGroup(GameMatcher.GameSession)
                .GetSingleEntity();

            if (session != null && session.hasNightAmount)
                session.nightAmount.Value = 0f;

            Shader.SetGlobalFloat(NightLightOnId, 0f);
        }

        private async void Restart()
        {
            await _transitionScreen.Show();
            await _sceneLoader.UnLoad(_gameSceneName);

            _sceneLoader.Load(_gameSceneName, LoadSceneMode.Additive, default, true).Forget();
        }

        public void Exit()
        {
            ExitAsync().Forget();
        }

        private async UniTaskVoid ExitAsync()
        {
            await _transitionScreen.Show();
            AudioRequests.Music(MusicId.Menu);
            await _sceneLoader.Load(_menuSceneName, LoadSceneMode.Additive, default, true);

            _sceneLoader.UnLoad(_gameSceneName).Forget();
        }

        public void CloseMenu()
        {
            _defeatCrumble?.Stop();
            _uIService.Hide(_gameOverMenu).AsAsyncUnitUniTask();
            _uIService.Hide(_victoryMenu).AsAsyncUnitUniTask();
        }

        public void OpenMenu()
        {
            BindRewards(_gameOverGoldReward, _gameOverGoldRewardValue);
            _uIService.Hide(_victoryMenu).AsAsyncUnitUniTask();
            _uIService.Show(_gameOverMenu).AsAsyncUnitUniTask();
            _defeatCrumble?.Play();
        }

        public void OpenVictory()
        {
            BindRewards(_victoryGoldReward, _victoryGoldRewardValue);
            BindStars();
            _defeatCrumble?.Stop();
            _uIService.Hide(_gameOverMenu).AsAsyncUnitUniTask();
            _uIService.Show(_victoryMenu).AsAsyncUnitUniTask();
        }

        private void BuildStars(VisualElement row)
        {
            if (row == null)
                return;

            for (var i = 0; i < _victoryStars.Length; i++)
            {
                var star = new LevelMapStar();
                star.AddToClassList("battle-star");

                if (i == _victoryStars.Length / 2)
                    star.AddToClassList("battle-star--mid");

                _victoryStars[i] = star;
                row.Add(star);
            }
        }

        // LevelStarsSystem rates the run on victory and leaves the result on the session.
        private void BindStars()
        {
            var stars = 0;
            var session = Contexts.sharedInstance.game
                .GetGroup(GameMatcher.GameSession)
                .GetSingleEntity();

            if (session != null && session.hasLevelStars)
                stars = session.levelStars.Value;

            for (var i = 0; i < _victoryStars.Length; i++)
                _victoryStars[i]?.SetFilled(i < stars);
        }

        private void BindRewards(VisualElement goldReward, Label goldRewardValue)
        {
            var gold = 0;
            var session = Contexts.sharedInstance.game
                .GetGroup(GameMatcher.GameSession)
                .GetSingleEntity();

            if (session != null && session.hasBattleTownGold)
                gold = session.battleTownGold.Value;

            if (goldRewardValue != null)
                goldRewardValue.text = NumberStrings.Get(gold);

            if (goldReward == null)
                return;

            if (gold > 0)
                goldReward.RemoveFromClassList("hide");
            else
                goldReward.AddToClassList("hide");
        }

        private void OnActiveSceneChanged(Scene _, Scene __)
        {
            if (!SceneManager.GetActiveScene().name.Equals(_gameSceneName))
                return;

            var session = Contexts.sharedInstance.game
                .GetGroup(GameMatcher.GameSession)
                .GetSingleEntity();

            if (session == null || !session.isForcedPause)
                return;

            if (session.isVictory)
                OpenVictory();
            else
                OpenMenu();
        }

        private void OnDestroy()
        {
            SceneManager.activeSceneChanged -= OnActiveSceneChanged;

            if (_gameOverRestartButton != null)
                _gameOverRestartButton.clickable.clicked -= Restart;
            if (_gameOverTownButton != null)
                _gameOverTownButton.clickable.clicked -= Town;
            if (_gameOverExitButton != null)
                _gameOverExitButton.clickable.clicked -= Exit;

            if (_victoryRestartButton != null)
                _victoryRestartButton.clickable.clicked -= Restart;
            if (_victoryTownButton != null)
                _victoryTownButton.clickable.clicked -= Town;
            if (_victoryExitButton != null)
                _victoryExitButton.clickable.clicked -= Exit;
        }
    }
}
