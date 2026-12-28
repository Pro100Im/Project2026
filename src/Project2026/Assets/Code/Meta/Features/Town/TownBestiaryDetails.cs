using Code.Game.Common.Entity;
using Code.Game.Common.UI;
using Code.Game.Features.Bestiary;
using Cysharp.Threading.Tasks;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;
using VContainer;

namespace Code.Meta.Features.Town
{
    // Passive view: everything about one enemy on a sheet over the book.
    // Which enemy is shown lives in ECS (TownBestiaryDetailsIndex).
    public class TownBestiaryDetails : MonoBehaviour
    {
        private static readonly string[] StatTitles = { "HP", "DAMAGE", "ATTACK EVERY", "SPEED", "RANGE", "REWARD" };
        private static readonly string[] DefenseTitles = { "PHYSICAL", "FIRE", "FROST", "LIGHTNING", "CHAOS", "LIGHT" };

        public static int StatCount => StatTitles.Length;
        public static int DefenseCount => DefenseTitles.Length;

        [SerializeField] private TownScreen _townScreen;

        private UIService _uIService;

        private VisualElement _menu;
        private Image _portrait;
        private Label _title;
        private Label _noTraits;
        private VisualElement _traitList;
        private Button _closeButton;
        private Label[] _stats;
        private Label[] _defense;

        private readonly List<TraitView> _traits = new(4);
        private int _visibilityVersion;

        [Inject]
        public void Construct(UIService uIService)
        {
            _uIService = uIService;
        }

        private void Start()
        {
            _menu = _townScreen.GetVisualElement("TownBestiaryDetails");
            _portrait = _townScreen.GetImage("BestiaryDetailsPortrait");
            _portrait.scaleMode = ScaleMode.ScaleToFit;
            _title = _townScreen.GetLabel("BestiaryDetailsTitle");
            _noTraits = _townScreen.GetLabel("BestiaryDetailsNoTraits");
            _traitList = _townScreen.GetVisualElement("BestiaryDetailsTraits");
            _closeButton = _townScreen.GetButton("BestiaryDetailsCloseButton");
            _stats = CreateRows(_townScreen.GetVisualElement("BestiaryDetailsStats"), StatTitles);
            _defense = CreateRows(_townScreen.GetVisualElement("BestiaryDetailsDefense"), DefenseTitles);

            _closeButton.clickable.clicked += CloseRequest;

            _menu.style.display = DisplayStyle.None;
            _uIService.Hide(_menu).Forget();
        }

        public void Show()
        {
            _visibilityVersion++;
            _menu.style.display = DisplayStyle.Flex;
            _uIService.Show(_menu).Forget();
        }

        public void Hide() => HideAsync(++_visibilityVersion).Forget();

        public void Set(Sprite portrait, string title, string[] stats, string[] defense, List<BestiaryTrait> traits)
        {
            _portrait.sprite = portrait;
            _title.text = title;

            for (var i = 0; i < _stats.Length; i++)
                _stats[i].text = stats[i];

            for (var i = 0; i < _defense.Length; i++)
                _defense[i].text = defense[i];

            while (_traits.Count < traits.Count)
                _traits.Add(new TraitView(_traitList));

            for (var i = 0; i < _traits.Count; i++)
                _traits[i].Set(i < traits.Count ? traits[i] : default);

            _noTraits.style.display = traits.Count == 0 ? DisplayStyle.Flex : DisplayStyle.None;
        }

        private static Label[] CreateRows(VisualElement parent, string[] titles)
        {
            var values = new Label[titles.Length];

            for (var i = 0; i < titles.Length; i++)
            {
                var row = TownBestiaryMenu.Create("bestiary-details-stat", parent);
                TownBestiaryMenu.CreateLabel("bestiary-details-stat__title", row).text = titles[i];
                values[i] = TownBestiaryMenu.CreateLabel("bestiary-details-stat__value", row);
            }

            return values;
        }

        private static void CloseRequest()
        {
            var request = CreateInputEntity.Empty();
            request.isTownBestiaryDetailsCloseRequested = true;
            request.isInput = true;
        }

        private async UniTaskVoid HideAsync(int version)
        {
            await _uIService.Hide(_menu);

            if (version == _visibilityVersion)
                _menu.style.display = DisplayStyle.None;
        }

        private void OnDestroy()
        {
            if (_closeButton != null)
                _closeButton.clickable.clicked -= CloseRequest;
        }

        private sealed class TraitView
        {
            private readonly VisualElement _root;
            private readonly Label _title;
            private readonly Label _description;

            public TraitView(VisualElement parent)
            {
                _root = TownBestiaryMenu.Create("bestiary-trait", parent);
                _title = TownBestiaryMenu.CreateLabel("bestiary-trait__title", _root);
                _description = TownBestiaryMenu.CreateLabel("bestiary-trait__description", _root);
            }

            public void Set(BestiaryTrait trait)
            {
                _root.style.display = trait.Title != null ? DisplayStyle.Flex : DisplayStyle.None;
                _title.text = trait.Title;
                _description.text = trait.Description;
            }
        }
    }
}
