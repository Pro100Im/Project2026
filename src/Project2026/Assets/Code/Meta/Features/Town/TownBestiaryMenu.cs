using Code.Game.Common.Entity;
using Code.Game.Common.UI;
using Code.Game.StaticData.Configs;
using Cysharp.Threading.Tasks;
using UnityEngine;
using UnityEngine.UIElements;
using VContainer;

namespace Code.Meta.Features.Town
{
    // Passive view: an open book with three enemies on each page. Which spread is open lives in ECS (TownBestiaryPage);
    // this class draws it, plays the page turn and sends requests.
    public class TownBestiaryMenu : MonoBehaviour
    {
        private static readonly string[] StatTitles =
        {
            "HP", "DAMAGE", "SPEED", "RANGE"
        };

        public static int StatCount => StatTitles.Length;

        private const int CardsPerPage = BestiaryCatalog.EntriesPerSpread / 2;
        private const float TurnSeconds = 0.36f;
        private const float TurnShade = 0.35f;

        [SerializeField] private TownScreen _townScreen;

        private UIService _uIService;

        private VisualElement _menu;
        private Label _pageLabel;
        private Label _countLabel;
        private Button _closeButton;
        private Button _previousButton;
        private Button _nextButton;

        // The two pages of the book and, above them, the two sides of the leaf being turned.
        private Page _left;
        private Page _right;
        private Page _leafLeft;
        private Page _leafRight;

        private readonly Card[] _cards = new Card[BestiaryCatalog.EntriesPerSpread];
        private IVisualElementScheduledItem _turn;
        private int _turnDirection;
        private float _turnTime;
        private int _visibilityVersion;

        [Inject]
        public void Construct(UIService uIService)
        {
            _uIService = uIService;
        }

        private void Start()
        {
            _menu = _townScreen.GetVisualElement("TownBestiaryMenu");
            _pageLabel = _townScreen.GetLabel("BestiaryPageLabel");
            _countLabel = _townScreen.GetLabel("BestiaryCountLabel");
            _closeButton = _townScreen.GetButton("TownBestiaryCloseButton");
            _previousButton = _townScreen.GetButton("BestiaryPreviousButton");
            _nextButton = _townScreen.GetButton("BestiaryNextButton");

            _left = new Page(_townScreen.GetVisualElement("BestiaryPageLeft"), true);
            _right = new Page(_townScreen.GetVisualElement("BestiaryPageRight"), true);
            _leafLeft = new Page(_townScreen.GetVisualElement("BestiaryLeafLeft"), false);
            _leafRight = new Page(_townScreen.GetVisualElement("BestiaryLeafRight"), false);
            _leafLeft.SetVisible(false);
            _leafRight.SetVisible(false);

            _turn = _menu.schedule.Execute(TickTurn).Every(0);
            _turn.Pause();

            _closeButton.clickable.clicked += CloseRequest;
            _previousButton.clickable.clicked += PreviousRequest;
            _nextButton.clickable.clicked += NextRequest;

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

        public void SetCounters(string page, string discovered)
        {
            _pageLabel.text = page;
            _countLabel.text = discovered;
        }

        public void SetNavigation(bool previous, bool next)
        {
            _previousButton.style.display = previous ? DisplayStyle.Flex : DisplayStyle.None;
            _nextButton.style.display = next ? DisplayStyle.Flex : DisplayStyle.None;
        }

        // Direction: 1 turns a leaf forward, -1 back, 0 shows the spread at once.
        public void SetSpread(Card[] cards, int direction)
        {
            FinishTurn(); // a quick second click: the leaf in the air lands first

            if (direction > 0)
            {
                _leafRight.Set(_cards, CardsPerPage);
                _leafLeft.Set(cards, 0);
                _right.Set(cards, CardsPerPage);
            }
            else if (direction < 0)
            {
                _leafLeft.Set(_cards, 0);
                _leafRight.Set(cards, CardsPerPage);
                _left.Set(cards, 0);
            }

            for (var i = 0; i < _cards.Length; i++)
                _cards[i] = cards[i];

            if (direction == 0)
            {
                _left.Set(_cards, 0);
                _right.Set(_cards, CardsPerPage);
                return;
            }

            _turnDirection = direction;
            _turnTime = 0f;
            ApplyTurn(0f);
            _turn.Resume();
        }

        private void TickTurn()
        {
            if (_turnDirection == 0)
                return;

            _turnTime += Time.unscaledDeltaTime;

            if (_turnTime >= TurnSeconds)
                FinishTurn();
            else
                ApplyTurn(_turnTime / TurnSeconds);
        }

        // The leaf rotates around the spine: seen from above its width is the cosine of the angle.
        private void ApplyTurn(float progress)
        {
            var angle = Mathf.SmoothStep(0f, 1f, progress) * Mathf.PI;
            var width = Mathf.Cos(angle);
            var firstHalf = width > 0f;
            var rightSide = firstHalf == _turnDirection > 0;

            _leafRight.SetVisible(rightSide);
            _leafLeft.SetVisible(!rightSide);
            (rightSide ? _leafRight : _leafLeft).SetTurn(Mathf.Abs(width), TurnShade);
        }

        private void FinishTurn()
        {
            if (_turnDirection == 0)
                return;

            _turnDirection = 0;
            _turn.Pause();
            _left.Set(_cards, 0);
            _right.Set(_cards, CardsPerPage);
            _leafLeft.SetVisible(false);
            _leafRight.SetVisible(false);
        }

        private void PreviousRequest() => PageRequest(-1);

        private void NextRequest() => PageRequest(1);

        private static void PageRequest(int direction)
        {
            var request = CreateInputEntity.Empty();
            request.AddTownBestiaryPageRequested(direction);
            request.isInput = true;
        }

        private static void DetailsRequest(int index)
        {
            var request = CreateInputEntity.Empty();
            request.AddTownBestiaryDetailsRequested(index);
            request.isInput = true;
        }

        private static void CloseRequest()
        {
            var request = CreateInputEntity.Empty();
            request.isTownBestiaryMenuCloseRequested = true;
            request.isInput = true;
        }

        private async UniTaskVoid HideAsync(int version)
        {
            await _uIService.Hide(_menu);

            if (version != _visibilityVersion)
                return;

            FinishTurn();
            _menu.style.display = DisplayStyle.None;
        }

        private void OnDestroy()
        {
            _turn?.Pause();

            if (_closeButton == null)
                return;

            _closeButton.clickable.clicked -= CloseRequest;
            _previousButton.clickable.clicked -= PreviousRequest;
            _nextButton.clickable.clicked -= NextRequest;
        }

        // Default value: an empty place at the end of the book.
        public readonly struct Card
        {
            public Card(int index, Sprite portrait, string title, bool discovered, string[] values)
            {
                Index = index;
                Portrait = portrait;
                Title = title;
                Discovered = discovered;
                Values = values;
            }

            public int Index { get; } // in BestiaryCatalog
            public Sprite Portrait { get; }
            public string Title { get; }
            public bool Discovered { get; }
            public string[] Values { get; }
        }

        private sealed class Page
        {
            private readonly VisualElement _root;
            private readonly VisualElement _shade;
            private readonly CardView[] _views = new CardView[CardsPerPage];

            // The leaf in the air shows the same cards, but its buttons do not react.
            public Page(VisualElement root, bool interactive)
            {
                _root = root;

                for (var i = 0; i < _views.Length; i++)
                    _views[i] = new CardView(root, interactive);

                _shade = Create("bestiary-page__shade", root);
            }

            public void Set(Card[] cards, int first)
            {
                for (var i = 0; i < _views.Length; i++)
                    _views[i].Set(cards[first + i]);
            }

            public void SetVisible(bool visible) =>
                _root.style.visibility = visible ? Visibility.Visible : Visibility.Hidden;

            public void SetTurn(float width, float shade)
            {
                _root.style.scale = new Scale(new Vector3(width, 1f, 1f));
                _shade.style.opacity = (1f - width) * shade;
            }
        }

        private sealed class CardView
        {
            private readonly VisualElement _root;
            private readonly Image _portrait;
            private readonly Label _title;
            private readonly Label[] _values = new Label[StatTitles.Length];
            private readonly Button _details;

            private int _index;

            public CardView(VisualElement parent, bool interactive)
            {
                _root = Create("bestiary-card", parent);

                var frame = Create("bestiary-card__frame", _root);
                Create("chrome", frame);

                _portrait = new Image { pickingMode = PickingMode.Ignore, scaleMode = ScaleMode.ScaleToFit };
                _portrait.AddToClassList("bestiary-card__portrait");
                frame.Add(_portrait);

                var info = Create("bestiary-card__info", _root);
                _title = CreateLabel("bestiary-card__title", info);

                for (var i = 0; i < _values.Length; i++)
                {
                    var row = Create("bestiary-stat", info);
                    CreateLabel("bestiary-stat__title", row).text = StatTitles[i];
                    _values[i] = CreateLabel("bestiary-stat__value", row);
                }

                _details = new Button { pickingMode = interactive ? PickingMode.Position : PickingMode.Ignore, focusable = interactive };
                _details.AddToClassList("paper-btn");
                _details.AddToClassList("paper-btn--s");
                _details.AddToClassList("paper-btn--green");
                _details.AddToClassList("bestiary-card__details");
                Create("chrome", _details);

                var label = new Label("DETAILS") { pickingMode = PickingMode.Ignore };
                label.AddToClassList("commonText");
                label.AddToClassList("paper-btn__label");
                _details.Add(label);
                _details.clickable.clicked += () => DetailsRequest(_index);
                info.Add(_details);
            }

            public void Set(Card card)
            {
                var used = card.Values != null;
                _root.style.display = used ? DisplayStyle.Flex : DisplayStyle.None;

                if (!used)
                    return;

                _index = card.Index;
                _details.SetEnabled(card.Discovered);
                _portrait.sprite = card.Portrait;
                _portrait.tintColor = card.Discovered ? Color.white : Color.black; // not killed yet: a silhouette
                _title.text = card.Title;

                for (var i = 0; i < _values.Length; i++)
                    _values[i].text = card.Values[i];
            }
        }

        internal static VisualElement Create(string className, VisualElement parent)
        {
            var element = new VisualElement { pickingMode = PickingMode.Ignore };
            element.AddToClassList(className);
            parent.Add(element);
            return element;
        }

        internal static Label CreateLabel(string className, VisualElement parent)
        {
            var label = new Label { pickingMode = PickingMode.Ignore };
            label.AddToClassList("paperText");
            label.AddToClassList(className);
            parent.Add(label);
            return label;
        }
    }
}
