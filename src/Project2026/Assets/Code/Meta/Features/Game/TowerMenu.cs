using Code.Game.Common.Entity;
using Code.Game.Common.UI;
using Code.Game.StaticData.Configs;
using Cysharp.Threading.Tasks;
using System;
using UnityEngine;
using UnityEngine.UIElements;
using VContainer;

namespace Code.Meta.Features.Game
{
    public class TowerMenu : MonoBehaviour
    {
        private const string LockedClass = "tower-choice--locked";
        private const string UnaffordableClass = "tower-choice--unaffordable";
        private const string BuildButtonSuffix = "Tower";

        private GameScreen _gameScreen;
        private UIService _uIService;
        private TowerRoster _roster;

        private VisualElement _towerBuildMenu;

        // One per roster entry; the button is named after the kind: "ArcherTower", "IceTower"...
        private TowerKind[] _buildKinds = Array.Empty<TowerKind>();
        private Button[] _buildButtons = Array.Empty<Button>();
        private Action[] _buildClicks = Array.Empty<Action>();
        private VisualElement[] _buildPrices = Array.Empty<VisualElement>();
        private ChoiceState[] _buildStates = Array.Empty<ChoiceState>();

        private Button _towerBuildsCloseButton;

        private VisualElement _towerUpgradeMenu;

        private Button _towerUpgradesCloseButton;
        private Button _towerUpgrade1Button;
        private Button _towerUpgrade2Button;

        private Image _towerUpgradeIcon1;
        private Image _towerUpgradeIcon2;

        private VisualElement _towerUpgradePrice1;
        private VisualElement _towerUpgradePrice2;
        private Label _towerUpgradePriceValue1;
        private Label _towerUpgradePriceValue2;

        private GameEntity _currentTowerEntity;
        private bool _upgradePriced1;
        private bool _upgradePriced2;
        private ChoiceState _upgradeState1 = ChoiceState.Unknown;
        private ChoiceState _upgradeState2 = ChoiceState.Unknown;

        private enum ChoiceState { Unknown, Available, Locked, Unaffordable }

        [Inject]
        public void Construct(UIService uIService, GameScreen gameScreen, TowerRoster roster)
        {
            _gameScreen = gameScreen;
            _uIService = uIService;
            _roster = roster;
        }

        private void Start()
        {
            _towerBuildMenu = _gameScreen.GetVisualElement("TowerBuildMenu");

            _towerBuildsCloseButton = _gameScreen.GetButton("TowerBuildsCloseButton");
            _towerBuildsCloseButton.clickable.clicked += CloseAndDeselectRequest;

            BindBuildButtons();

            _towerUpgradeMenu = _gameScreen.GetVisualElement("TowerUpgradeMenu");

            _towerUpgrade1Button = _gameScreen.GetButton("TowerUpgrade1");
            _towerUpgrade2Button = _gameScreen.GetButton("TowerUpgrade2");
            _towerUpgradesCloseButton = _gameScreen.GetButton("TowerUpgradesCloseButton");

            _towerUpgradeIcon1 = _gameScreen.GetImage("UpgradeIcon1");
            _towerUpgradeIcon2 = _gameScreen.GetImage("UpgradeIcon2");

            _towerUpgradePrice1 = _gameScreen.GetVisualElement("UpgradePrice1");
            _towerUpgradePrice2 = _gameScreen.GetVisualElement("UpgradePrice2");
            _towerUpgradePriceValue1 = _gameScreen.GetLabel("UpgradePrice1Value");
            _towerUpgradePriceValue2 = _gameScreen.GetLabel("UpgradePrice2Value");

            _towerUpgrade1Button.clickable.clicked += UpgradeTower1;
            _towerUpgrade2Button.clickable.clicked += UpgradeTower2;
            _towerUpgradesCloseButton.clickable.clicked += CloseAndDeselectRequest;

            _uIService.Hide(_towerBuildMenu).Forget();
            _uIService.Hide(_towerUpgradeMenu).Forget();
        }

        private void BindBuildButtons()
        {
            var count = _roster.Count;

            _buildKinds = new TowerKind[count];
            _buildButtons = new Button[count];
            _buildClicks = new Action[count];
            _buildPrices = new VisualElement[count];
            _buildStates = new ChoiceState[count];

            for (var i = 0; i < count; i++)
            {
                var kind = _roster.Get(i).Kind;
                var button = _gameScreen.GetButton(kind + BuildButtonSuffix);

                _buildKinds[i] = kind;
                _buildButtons[i] = button;
                _buildStates[i] = ChoiceState.Unknown;

                if (button == null)
                    continue;

                _buildPrices[i] = button.Q("Price");

                var priceValue = button.Q<Label>("PriceValue");
                if (priceValue != null)
                    priceValue.text = NumberStrings.Get(_roster.Get(i).BuildPrice);

                _buildClicks[i] = () => BuildTower(kind);
                button.clickable.clicked += _buildClicks[i];
            }
        }

        public void SetBuildOption(TowerKind kind, bool available, bool affordable)
        {
            for (var i = 0; i < _buildKinds.Length; i++)
            {
                if (_buildKinds[i] != kind)
                    continue;

                if (_buildButtons[i] != null)
                    _buildStates[i] = ApplyState(_buildButtons[i], _buildPrices[i], true, _buildStates[i], ToState(available, affordable));

                return;
            }
        }

        // Called every frame while the upgrade menu is open; prices are shown only once upgrades are unlocked.
        public void SetUpgradeState(bool unlocked, bool affordable1, bool affordable2)
        {
            if (_towerUpgrade1Button == null)
                return;

            _upgradeState1 = ApplyState(_towerUpgrade1Button, _towerUpgradePrice1, _upgradePriced1, _upgradeState1, ToState(unlocked, affordable1));
            _upgradeState2 = ApplyState(_towerUpgrade2Button, _towerUpgradePrice2, _upgradePriced2, _upgradeState2, ToState(unlocked, affordable2));
        }

        private static ChoiceState ToState(bool available, bool affordable) =>
            !available ? ChoiceState.Locked
            : affordable ? ChoiceState.Available
            : ChoiceState.Unaffordable;

        private static ChoiceState ApplyState(Button button, VisualElement price, bool priced, ChoiceState current, ChoiceState next)
        {
            if (current == next || button == null)
                return current;

            button.SetEnabled(next == ChoiceState.Available);
            button.EnableInClassList(LockedClass, next == ChoiceState.Locked);
            button.EnableInClassList(UnaffordableClass, next == ChoiceState.Unaffordable);

            if (price != null)
                price.style.visibility = priced && next != ChoiceState.Locked ? Visibility.Visible : Visibility.Hidden;

            return next;
        }

        public void OpenTowerBuildMenu(Vector2 screenPos, GameEntity entity)
        {
            _currentTowerEntity = entity;

            _uIService.MoveToScreenToPos(screenPos, _gameScreen.GetRoot(), _towerBuildMenu);
            _uIService.Show(_towerBuildMenu).AsAsyncUnitUniTask();
        }

        private void CloseRequest()
        {
            var request = CreateMetaEntity.Empty();
            request.isTowerMenuCloseRequest = true;

            _currentTowerEntity = null;
        }

        private void CloseAndDeselectRequest()
        {
            var request = CreateMetaEntity.Empty();
            request.isTowerMenuCloseRequest = true;

            if (_currentTowerEntity != null && _currentTowerEntity.hasId)
                request.AddTargetId(_currentTowerEntity.id.Value);

            _currentTowerEntity = null;
        }

        public void CloseTowerBuilds()
        {
            _currentTowerEntity = null;

            _uIService.Hide(_towerBuildMenu).AsAsyncUnitUniTask();
        }

        private void BuildTower(TowerKind kind)
        {
            if (_currentTowerEntity != null && !_currentTowerEntity.hasTowerBuildRequest)
                _currentTowerEntity.AddTowerBuildRequest(kind);

            CloseRequest();
        }

        public void OpenTowerUpgradeMenu(Vector2 screenPos, GameEntity entity)
        {
            _currentTowerEntity = entity;

            _upgradePriced1 = SetUpgradePrice(entity, 0, _towerUpgradePriceValue1);
            _upgradePriced2 = SetUpgradePrice(entity, 1, _towerUpgradePriceValue2);

            // Another tower may have other prices: hide them until the render system pushes this tower's state.
            _upgradeState1 = ChoiceState.Unknown;
            _upgradeState2 = ChoiceState.Unknown;
            HidePrice(_towerUpgradePrice1);
            HidePrice(_towerUpgradePrice2);

            if (entity.towerUpgrade.Value.Length > 1)
            {
                _towerUpgradeIcon1.sprite = entity.towerUpgradeIcon.Value[0];
                _uIService.Show(_towerUpgrade1Button).AsAsyncUnitUniTask();

                _towerUpgradeIcon2.sprite = entity.towerUpgradeIcon.Value[1];
                _uIService.Show(_towerUpgrade2Button).AsAsyncUnitUniTask();
            }
            else
            {
                _uIService.Hide(_towerUpgrade2Button).AsAsyncUnitUniTask();
                _towerUpgradeIcon1.sprite = entity.towerUpgradeIcon.Value[0];
                _uIService.Show(_towerUpgrade1Button).AsAsyncUnitUniTask();
            }

            _uIService.MoveToScreenToPos(screenPos, _gameScreen.GetRoot(), _towerUpgradeMenu);
            _uIService.Show(_towerUpgradeMenu).AsAsyncUnitUniTask();
        }

        private static bool SetUpgradePrice(GameEntity tower, int index, Label value)
        {
            var priced = tower.hasTowerUpgradePrice && index < tower.towerUpgradePrice.Value.Length;

            if (priced && value != null)
                value.text = NumberStrings.Get(tower.towerUpgradePrice.Value[index]);

            return priced;
        }

        private static void HidePrice(VisualElement price)
        {
            if (price != null)
                price.style.visibility = Visibility.Hidden;
        }

        public void CloseTowerUpgrades()
        {
            _currentTowerEntity = null;

            _uIService.Hide(_towerUpgradeMenu).AsAsyncUnitUniTask();
            _uIService.Hide(_towerUpgrade1Button).AsAsyncUnitUniTask();
            _uIService.Hide(_towerUpgrade2Button).AsAsyncUnitUniTask();
        }

        private void UpgradeTower2()
        {
            if (_currentTowerEntity != null)
                _currentTowerEntity.AddTowerUpgradeRequest(1);

            CloseRequest();
        }

        private void UpgradeTower1()
        {
            if (_currentTowerEntity != null)
                _currentTowerEntity.AddTowerUpgradeRequest(0);

            CloseRequest();
        }

        private void OnDestroy()
        {
            for (var i = 0; i < _buildButtons.Length; i++)
            {
                if (_buildButtons[i] != null && _buildClicks[i] != null)
                    _buildButtons[i].clickable.clicked -= _buildClicks[i];
            }

            if (_towerBuildsCloseButton != null)
                _towerBuildsCloseButton.clickable.clicked -= CloseAndDeselectRequest;

            if (_towerUpgrade1Button != null)
                _towerUpgrade1Button.clickable.clicked -= UpgradeTower1;
            if (_towerUpgrade2Button != null)
                _towerUpgrade2Button.clickable.clicked -= UpgradeTower2;
            if (_towerUpgradesCloseButton != null)
                _towerUpgradesCloseButton.clickable.clicked -= CloseAndDeselectRequest;
        }
    }
}
