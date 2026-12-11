using System.Globalization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Input;
using System.Windows.Media;
using StiForms.Models;
using StiForms.Services;
using Wpf.Ui.Controls;
using UiButton = Wpf.Ui.Controls.Button;
using UiTextBox = Wpf.Ui.Controls.TextBox;

namespace StiForms;

public partial class MainWindow : FluentWindow
{
    private enum FieldKind
    {
        Text,
        Integer,
        Date,
        Time,
        TextArea,
        Dropdown,
        Radio,
        Boolean,
        ArrayChecklist,
    }

    private sealed class ArrayRowEntry
    {
        public required CheckBox Check { get; init; }
        public required Border RowBorder { get; init; }
        public required string Label { get; init; }
    }

    private sealed class FieldBinding
    {
        public required string Name { get; init; }
        public required string Title { get; init; }
        public required bool Required { get; init; }
        public required FieldKind Kind { get; init; }
        public required FrameworkElement Container { get; init; }
        public UiTextBox? TextBox { get; init; }
        public ComboBox? ComboBox { get; init; }
        public List<RadioButton>? RadioButtons { get; init; }
        public CheckBox? CheckBox { get; init; }
        public List<ArrayRowEntry>? ArrayEntries { get; init; }
        public StackPanel? ArrayListPanel { get; init; }
        public System.Windows.Controls.TextBlock? ArrayCounterText { get; init; }
        public UiTextBox? ArrayAddInput { get; init; }
        public FrameworkElement? FocusTarget { get; init; }
    }

    private readonly LoadedForm _loaded;
    private readonly bool _jsonOutput;
    private readonly Dictionary<string, FieldBinding> _bindings = new(StringComparer.Ordinal);
    private readonly Dictionary<FrameworkElement, UiElement> _elementContainers = new();
    private StackPanel? _olaPreviewContainer;
    private UiTextBox? _olaPreviewBox;
    private EnvStore? _olaEnvStore;

    private static readonly Dictionary<string, string> OlaTemplateMap = new(StringComparer.Ordinal)
    {
        ["🔊 HP - BIOS"] = "bios/hp_bios.html",
        ["🐢 Lentidão"] = "desempenho/lentidao.html",
        ["📸 Pedir fotos do equipamento"] = "solicitacoes/pedir_fotos.html",
        ["⛔ Equipamento fora do domínio"] = "dominio/fora_dominio.html",
        ["📞 Telefone com problema"] = "telefonia/problema_telefone.html",
        ["📞 Ligar e desligar telefone"] = "telefonia/desconectar_e_conectar_telefone.html",
        ["📞 Troca do nome do ramal"] = "telefonia/troca_ramal.html",
        ["📞 Instalar o telefone pela primeira vez"] = "telefonia/instalar_telefone.html",
        ["📞 Liberação de telefone para ligar para celular"] = "telefonia/liberacao_celular.html",
        ["📞 Ensinando a fazer ligações externas e interurbanos"] = "telefonia/telefones_externos_e_interurbanos.html",
        ["🔌 Verificar cabos do telefone"] = "telefonia/teste_cabos.html",
    };

    public string? RenderedOutput { get; private set; }

    public MainWindow(LoadedForm loaded, bool jsonOutput)
    {
        _loaded = loaded;
        _jsonOutput = jsonOutput;

        InitializeComponent();

        Title = loaded.DisplayTitle;
        AppTitleBar.Title = loaded.DisplayTitle;

        try
        {
            var iconUri = new Uri("pack://application:,,,/Assets/app.ico", UriKind.Absolute);
            Icon = System.Windows.Media.Imaging.BitmapFrame.Create(iconUri);
        }
        catch
        {
            // Mantém o ícone padrão caso Assets/app.ico ainda não exista
        }

        BuildFormUi();
        UpdateVisibility();

        Loaded += (_, _) =>
        {
            Activate();
            FocusFirstVisibleControl();
        };
    }

    private void BuildFormUi()
    {
        foreach (var el in _loaded.LayoutElements)
        {
            var ui = BuildElement(el);
            if (ui is not null)
            {
                if (ui is FrameworkElement fe)
                {
                    fe.Margin = new Thickness(0, 0, 0, 12);
                }
                FormContainer.Children.Add(ui);

                if (string.Equals(_loaded.FormName, "ola", StringComparison.OrdinalIgnoreCase) &&
                    string.Equals(el.Scope, "#/properties/tipo", StringComparison.Ordinal))
                {
                    _olaEnvStore = EnvStore.LoadFromRepoRoot(_loaded.RepoRoot);
                    var lbl = new System.Windows.Controls.TextBlock
                    {
                        Text = "Prévia da mensagem (somente leitura):",
                        FontWeight = FontWeights.SemiBold,
                        FontSize = 13,
                        Margin = new Thickness(0, 0, 0, 6),
                    };
                    lbl.SetResourceReference(System.Windows.Controls.TextBlock.ForegroundProperty, "TextFillColorSecondaryBrush");

                    _olaPreviewBox = new UiTextBox
                    {
                        IsReadOnly = true,
                        AcceptsReturn = true,
                        TextWrapping = TextWrapping.Wrap,
                        VerticalScrollBarVisibility = ScrollBarVisibility.Auto,
                        VerticalContentAlignment = VerticalAlignment.Top,
                        MaxHeight = 220,
                    };

                    _olaPreviewContainer = new StackPanel
                    {
                        Margin = new Thickness(0, 0, 0, 12),
                        Visibility = Visibility.Collapsed,
                    };
                    _olaPreviewContainer.Children.Add(lbl);
                    _olaPreviewContainer.Children.Add(_olaPreviewBox);
                    FormContainer.Children.Add(_olaPreviewContainer);
                }
            }
        }
    }

    private UIElement? BuildElement(UiElement el)
    {
        switch (el.ElementType)
        {
            case "HorizontalLayout":
            {
                if (el.Elements.Count == 0)
                {
                    return null;
                }

                var grid = new Grid();
                for (int i = 0; i < el.Elements.Count; i++)
                {
                    grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
                    var childUi = BuildElement(el.Elements[i]);
                    if (childUi is FrameworkElement fe)
                    {
                        fe.Margin = new Thickness(i == 0 ? 0 : 6, 0, i == el.Elements.Count - 1 ? 0 : 6, 0);
                        Grid.SetColumn(fe, i);
                        grid.Children.Add(fe);
                    }
                }
                _elementContainers[grid] = el;
                return grid;
            }
            case "VerticalLayout":
            {
                if (el.Elements.Count == 0)
                {
                    return null;
                }

                var stack = new StackPanel();
                foreach (var child in el.Elements)
                {
                    var childUi = BuildElement(child);
                    if (childUi is FrameworkElement fe)
                    {
                        fe.Margin = new Thickness(0, 0, 0, 10);
                        stack.Children.Add(fe);
                    }
                }
                _elementContainers[stack] = el;
                return stack;
            }
            default:
            {
                if (string.IsNullOrEmpty(el.Scope))
                {
                    return null;
                }

                var fieldName = el.Scope.StartsWith("#/properties/", StringComparison.Ordinal)
                    ? el.Scope["#/properties/".Length..]
                    : el.Scope;

                if (!_loaded.Config.Schema.Properties.TryGetValue(fieldName, out var prop))
                {
                    return null;
                }

                var opts = _loaded.FieldOptions.TryGetValue(fieldName, out var o) ? o : new UiOptions();
                _loaded.ResolvedDefaults.TryGetValue(fieldName, out var defVal);
                bool required = _loaded.Config.Schema.Required.Contains(fieldName);

                var binding = CreateFieldBinding(fieldName, prop, opts, defVal, required);
                _bindings[fieldName] = binding;
                return binding.Container;
            }
        }
    }

    private FieldBinding CreateFieldBinding(
        string name,
        SchemaProperty prop,
        UiOptions opts,
        ResolvedDefault? defaultVal,
        bool required)
    {
        var title = prop.Title ?? name;
        var kind = DetermineFieldKind(name, prop, opts);

        var wrapper = new StackPanel();
        var labelText = required ? $"{title.TrimEnd(':')} *" : title;
        var label = new System.Windows.Controls.TextBlock
        {
            Text = labelText,
            FontWeight = FontWeights.SemiBold,
            FontSize = 13,
            Margin = new Thickness(0, 0, 0, 6),
        };
        label.SetResourceReference(System.Windows.Controls.TextBlock.ForegroundProperty, "TextFillColorPrimaryBrush");
        wrapper.Children.Add(label);

        var placeholder = opts.Placeholder ?? "Digite aqui...";

        switch (kind)
        {
            case FieldKind.Text:
            case FieldKind.Integer:
            {
                var tb = new UiTextBox
                {
                    PlaceholderText = placeholder,
                    Text = defaultVal is ResolvedDefault.Text t ? t.Value : string.Empty,
                };

                if (kind == FieldKind.Integer)
                {
                    tb.PreviewTextInput += (_, e) =>
                    {
                        e.Handled = !e.Text.All(c => char.IsAsciiDigit(c) || c == '-');
                    };
                }

                tb.TextChanged += (_, _) => OnFieldChanged();
                tb.KeyDown += (_, e) =>
                {
                    if (e.Key == Key.Enter)
                    {
                        e.Handled = true;
                        SubmitForm();
                    }
                };

                wrapper.Children.Add(tb);
                return new FieldBinding
                {
                    Name = name,
                    Title = title,
                    Required = required,
                    Kind = kind,
                    Container = wrapper,
                    TextBox = tb,
                    FocusTarget = tb,
                };
            }

            case FieldKind.Date:
            {
                var initialDate = defaultVal is ResolvedDefault.Text dt && !string.IsNullOrWhiteSpace(dt.Value)
                    ? FormValidator.IsoToBrDate(dt.Value)
                    : string.Empty;

                var dateGrid = new Grid();
                dateGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
                dateGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
                dateGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
                dateGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });

                var tb = new UiTextBox
                {
                    PlaceholderText = "DD/MM/AAAA",
                    Text = initialDate,
                    Margin = new Thickness(0, 0, 6, 0),
                };
                tb.TextChanged += (_, _) => OnFieldChanged();
                tb.KeyDown += (_, e) =>
                {
                    if (e.Key == Key.Enter)
                    {
                        e.Handled = true;
                        SubmitForm();
                    }
                };
                Grid.SetColumn(tb, 0);

                var btnCalendar = new UiButton
                {
                    Content = "📅",
                    ToolTip = "Abrir calendário",
                    Margin = new Thickness(0, 0, 6, 0),
                    Padding = new Thickness(10, 6, 10, 6),
                };
                Grid.SetColumn(btnCalendar, 1);

                var calendar = new System.Windows.Controls.Calendar
                {
                    IsTodayHighlighted = true,
                    DisplayDate = DateTime.Today,
                };
                var calBorder = new Border
                {
                    Padding = new Thickness(6),
                    CornerRadius = new CornerRadius(8),
                    BorderThickness = new Thickness(1),
                    Background = new SolidColorBrush(Color.FromRgb(0x20, 0x20, 0x24)),
                    BorderBrush = new SolidColorBrush(Color.FromRgb(0x45, 0x45, 0x4D)),
                    Child = calendar,
                };
                var calPopup = new Popup
                {
                    PlacementTarget = btnCalendar,
                    Placement = PlacementMode.Bottom,
                    StaysOpen = false,
                    AllowsTransparency = true,
                    Child = calBorder,
                };
                calendar.SelectedDatesChanged += (_, _) =>
                {
                    if (calendar.SelectedDate is { } sel)
                    {
                        tb.Text = sel.ToString("dd/MM/yyyy", CultureInfo.InvariantCulture);
                        calPopup.IsOpen = false;
                    }
                };
                btnCalendar.Click += (_, _) =>
                {
                    DateTime? minDate = null;
                    if (string.Equals(name, "data_retorno", StringComparison.Ordinal) &&
                        _bindings.TryGetValue("data_saida", out var saidaBinding) &&
                        DateTime.TryParseExact(saidaBinding.TextBox?.Text.Trim(), "dd/MM/yyyy", CultureInfo.InvariantCulture, DateTimeStyles.None, out var saidaDt))
                    {
                        minDate = saidaDt;
                    }

                    calendar.DisplayDateStart = minDate;

                    if (DateTime.TryParseExact(tb.Text.Trim(), "dd/MM/yyyy", CultureInfo.InvariantCulture, DateTimeStyles.None, out var parsed))
                    {
                        var target = minDate.HasValue && parsed < minDate.Value ? minDate.Value : parsed;
                        calendar.DisplayDate = target;
                        calendar.SelectedDate = target;
                    }
                    else
                    {
                        var target = minDate.HasValue && DateTime.Today < minDate.Value ? minDate.Value : DateTime.Today;
                        calendar.DisplayDate = target;
                        calendar.SelectedDate = target;
                    }
                    calPopup.IsOpen = !calPopup.IsOpen;
                };

                var btnToday = new UiButton
                {
                    Content = "Hoje",
                    Margin = new Thickness(0, 0, 6, 0),
                    Padding = new Thickness(12, 6, 12, 6),
                };
                btnToday.Click += (_, _) =>
                {
                    tb.Text = DateTime.Now.ToString("dd/MM/yyyy", CultureInfo.InvariantCulture);
                };
                Grid.SetColumn(btnToday, 2);

                var btnTomorrow = new UiButton
                {
                    Content = "Amanhã",
                    Padding = new Thickness(12, 6, 12, 6),
                };
                btnTomorrow.Click += (_, _) =>
                {
                    tb.Text = DateTime.Now.AddDays(1).ToString("dd/MM/yyyy", CultureInfo.InvariantCulture);
                };
                Grid.SetColumn(btnTomorrow, 3);

                dateGrid.Children.Add(tb);
                dateGrid.Children.Add(btnCalendar);
                dateGrid.Children.Add(btnToday);
                dateGrid.Children.Add(btnTomorrow);
                wrapper.Children.Add(dateGrid);
                wrapper.Children.Add(calPopup);

                return new FieldBinding
                {
                    Name = name,
                    Title = title,
                    Required = required,
                    Kind = kind,
                    Container = wrapper,
                    TextBox = tb,
                    FocusTarget = tb,
                };
            }

            case FieldKind.Time:
            {
                var timeGrid = new Grid();
                timeGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
                timeGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });

                var tb = new UiTextBox
                {
                    PlaceholderText = "HH:MM",
                    Text = defaultVal is ResolvedDefault.Text t ? t.Value : string.Empty,
                    Margin = new Thickness(0, 0, 6, 0),
                };
                tb.TextChanged += (_, _) => OnFieldChanged();
                tb.KeyDown += (_, e) =>
                {
                    if (e.Key == Key.Enter)
                    {
                        e.Handled = true;
                        SubmitForm();
                    }
                };
                Grid.SetColumn(tb, 0);

                var btnClock = new UiButton
                {
                    Content = "🕒",
                    ToolTip = "Selecionar hora e minuto",
                    Padding = new Thickness(10, 6, 10, 6),
                };
                Grid.SetColumn(btnClock, 1);

                var hours = Enumerable.Range(0, 24).Select(h => h.ToString("D2", CultureInfo.InvariantCulture)).ToList();
                var minutes = Enumerable.Range(0, 60).Select(m => m.ToString("D2", CultureInfo.InvariantCulture)).ToList();

                var cbHour = new ComboBox { ItemsSource = hours, Width = 72, Margin = new Thickness(0, 0, 6, 0) };
                var cbMin = new ComboBox { ItemsSource = minutes, Width = 72, Margin = new Thickness(0, 0, 6, 0) };
                var btnApplyTime = new UiButton
                {
                    Content = "OK",
                    Appearance = ControlAppearance.Primary,
                    Padding = new Thickness(12, 6, 12, 6),
                };

                var timeRow = new StackPanel { Orientation = Orientation.Horizontal };
                timeRow.Children.Add(cbHour);
                timeRow.Children.Add(new System.Windows.Controls.TextBlock
                {
                    Text = ":",
                    VerticalAlignment = VerticalAlignment.Center,
                    FontWeight = FontWeights.Bold,
                    Margin = new Thickness(0, 0, 6, 0),
                });
                timeRow.Children.Add(cbMin);
                timeRow.Children.Add(btnApplyTime);

                var timeBorder = new Border
                {
                    Padding = new Thickness(10),
                    CornerRadius = new CornerRadius(8),
                    BorderThickness = new Thickness(1),
                    Background = new SolidColorBrush(Color.FromRgb(0x20, 0x20, 0x24)),
                    BorderBrush = new SolidColorBrush(Color.FromRgb(0x45, 0x45, 0x4D)),
                    Child = timeRow,
                };
                var timePopup = new Popup
                {
                    PlacementTarget = btnClock,
                    Placement = PlacementMode.Bottom,
                    StaysOpen = false,
                    AllowsTransparency = true,
                    Child = timeBorder,
                };

                void ApplySelectedTime()
                {
                    if (cbHour.SelectedItem is string h && cbMin.SelectedItem is string m)
                    {
                        tb.Text = $"{h}:{m}";
                    }
                }

                cbHour.SelectionChanged += (_, _) => ApplySelectedTime();
                cbMin.SelectionChanged += (_, _) => ApplySelectedTime();
                btnApplyTime.Click += (_, _) =>
                {
                    ApplySelectedTime();
                    timePopup.IsOpen = false;
                };
                btnClock.Click += (_, _) =>
                {
                    var parts = tb.Text.Trim().Split(':');
                    string curH = parts.Length >= 1 && hours.Contains(parts[0]) ? parts[0] : DateTime.Now.Hour.ToString("D2", CultureInfo.InvariantCulture);
                    string curM = parts.Length >= 2 && minutes.Contains(parts[1]) ? parts[1] : DateTime.Now.Minute.ToString("D2", CultureInfo.InvariantCulture);
                    cbHour.SelectedItem = curH;
                    cbMin.SelectedItem = curM;
                    timePopup.IsOpen = !timePopup.IsOpen;
                };

                timeGrid.Children.Add(tb);
                timeGrid.Children.Add(btnClock);
                wrapper.Children.Add(timeGrid);
                wrapper.Children.Add(timePopup);

                return new FieldBinding
                {
                    Name = name,
                    Title = title,
                    Required = required,
                    Kind = kind,
                    Container = wrapper,
                    TextBox = tb,
                    FocusTarget = tb,
                };
            }

            case FieldKind.TextArea:
            {
                int rows = Math.Max(opts.Rows ?? 4, 3);
                double height = Math.Min(rows * 24.0 + 18.0, 240.0);
                var tb = new UiTextBox
                {
                    PlaceholderText = placeholder,
                    Text = defaultVal is ResolvedDefault.Text t ? t.Value : string.Empty,
                    AcceptsReturn = true,
                    TextWrapping = TextWrapping.Wrap,
                    VerticalScrollBarVisibility = ScrollBarVisibility.Auto,
                    VerticalContentAlignment = VerticalAlignment.Top,
                    Height = height,
                };
                tb.TextChanged += (_, _) => OnFieldChanged();

                wrapper.Children.Add(tb);
                return new FieldBinding
                {
                    Name = name,
                    Title = title,
                    Required = required,
                    Kind = kind,
                    Container = wrapper,
                    TextBox = tb,
                    FocusTarget = tb,
                };
            }

            case FieldKind.Dropdown:
            {
                var options = prop.EnumValues ?? new List<string>();
                var combo = new ComboBox
                {
                    ItemsSource = options,
                    HorizontalAlignment = HorizontalAlignment.Stretch,
                };

                if (defaultVal is ResolvedDefault.Text defText)
                {
                    int idx = options.IndexOf(defText.Value);
                    combo.SelectedIndex = idx >= 0 ? idx : (options.Count > 0 ? 0 : -1);
                }
                else if (options.Count > 0)
                {
                    combo.SelectedIndex = 0;
                }

                combo.SelectionChanged += (_, _) => OnFieldChanged();
                wrapper.Children.Add(combo);

                return new FieldBinding
                {
                    Name = name,
                    Title = title,
                    Required = required,
                    Kind = kind,
                    Container = wrapper,
                    ComboBox = combo,
                    FocusTarget = combo,
                };
            }

            case FieldKind.Radio:
            {
                var options = prop.EnumValues ?? new List<string>();
                string? defText = defaultVal is ResolvedDefault.Text dt ? dt.Value : null;
                var radios = new List<RadioButton>();

                Panel panel = options.Count <= 4
                    ? new WrapPanel { Orientation = Orientation.Horizontal }
                    : new StackPanel();

                for (int i = 0; i < options.Count; i++)
                {
                    var opt = options[i];
                    var rb = new RadioButton
                    {
                        Content = opt,
                        GroupName = $"group_{name}",
                        Margin = new Thickness(0, 2, 16, 4),
                        IsChecked = defText is not null ? string.Equals(opt, defText, StringComparison.Ordinal) : i == 0,
                    };
                    rb.Checked += (_, _) => OnFieldChanged();
                    radios.Add(rb);
                    panel.Children.Add(rb);
                }

                if (radios.Count > 0 && !radios.Any(r => r.IsChecked == true))
                {
                    radios[0].IsChecked = true;
                }

                wrapper.Children.Add(panel);
                return new FieldBinding
                {
                    Name = name,
                    Title = title,
                    Required = required,
                    Kind = kind,
                    Container = wrapper,
                    RadioButtons = radios,
                    FocusTarget = radios.FirstOrDefault(),
                };
            }

            case FieldKind.Boolean:
            {
                var chk = new CheckBox
                {
                    Content = "Ativado",
                    IsChecked = defaultVal is ResolvedDefault.Bool b && b.Value,
                };
                chk.Checked += (_, _) => OnFieldChanged();
                chk.Unchecked += (_, _) => OnFieldChanged();
                wrapper.Children.Add(chk);

                return new FieldBinding
                {
                    Name = name,
                    Title = title,
                    Required = required,
                    Kind = kind,
                    Container = wrapper,
                    CheckBox = chk,
                    FocusTarget = chk,
                };
            }

            default: // ArrayChecklist
            {
                var card = new Border
                {
                    Padding = new Thickness(10),
                    CornerRadius = new CornerRadius(8),
                    BorderThickness = new Thickness(1),
                };
                card.SetResourceReference(Border.BackgroundProperty, "CardBackgroundFillColorDefaultBrush");
                card.SetResourceReference(Border.BorderBrushProperty, "CardStrokeColorDefaultBrush");

                var cardStack = new StackPanel();
                var entries = new List<ArrayRowEntry>();
                var listPanel = new StackPanel();
                var listScroll = new ScrollViewer
                {
                    VerticalScrollBarVisibility = ScrollBarVisibility.Auto,
                    HorizontalScrollBarVisibility = ScrollBarVisibility.Disabled,
                    MaxHeight = 210,
                    Content = listPanel,
                };

                var searchBox = new UiTextBox
                {
                    PlaceholderText = "Pesquisar...",
                    Margin = new Thickness(0, 0, 0, 6),
                    Visibility = Visibility.Collapsed,
                };
                searchBox.TextChanged += (_, _) =>
                {
                    var query = searchBox.Text.Trim();
                    var compare = CultureInfo.InvariantCulture.CompareInfo;
                    foreach (var entry in entries)
                    {
                        bool match = string.IsNullOrEmpty(query) ||
                                     compare.IndexOf(entry.Label, query, CompareOptions.IgnoreCase | CompareOptions.IgnoreNonSpace) >= 0;
                        entry.RowBorder.Visibility = match ? Visibility.Visible : Visibility.Collapsed;
                    }
                };

                var counterText = new System.Windows.Controls.TextBlock
                {
                    FontSize = 12,
                    VerticalAlignment = VerticalAlignment.Center,
                };
                counterText.SetResourceReference(System.Windows.Controls.TextBlock.ForegroundProperty, "TextFillColorSecondaryBrush");

                var toolbar = new Grid { Margin = new Thickness(0, 0, 0, 6) };
                toolbar.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
                toolbar.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
                toolbar.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });

                Grid.SetColumn(counterText, 0);
                toolbar.Children.Add(counterText);

                var btnAll = new UiButton
                {
                    Content = "Todos",
                    Appearance = ControlAppearance.Transparent,
                    Padding = new Thickness(8, 2, 8, 2),
                    Margin = new Thickness(0, 0, 4, 0),
                };
                Grid.SetColumn(btnAll, 1);
                toolbar.Children.Add(btnAll);

                var btnNone = new UiButton
                {
                    Content = "Nenhum",
                    Appearance = ControlAppearance.Transparent,
                    Padding = new Thickness(8, 2, 8, 2),
                };
                Grid.SetColumn(btnNone, 2);
                toolbar.Children.Add(btnNone);

                cardStack.Children.Add(searchBox);
                cardStack.Children.Add(toolbar);
                cardStack.Children.Add(listScroll);

                void RefreshCounter()
                {
                    int checkedCount = entries.Count(e => e.Check.IsChecked == true);
                    counterText.Text = $"{checkedCount}/{entries.Count} selecionados";
                    toolbar.Visibility = entries.Count > 0 ? Visibility.Visible : Visibility.Collapsed;
                }

                void AddItemRow(string itemLabel, bool isChecked)
                {
                    var rowGrid = new Grid();
                    rowGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
                    rowGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });

                    var chk = new CheckBox
                    {
                        Content = itemLabel,
                        IsChecked = isChecked,
                        VerticalAlignment = VerticalAlignment.Center,
                    };
                    chk.Checked += (_, _) => { RefreshCounter(); OnFieldChanged(); };
                    chk.Unchecked += (_, _) => { RefreshCounter(); OnFieldChanged(); };
                    Grid.SetColumn(chk, 0);
                    rowGrid.Children.Add(chk);

                    var rowBorder = new Border
                    {
                        Margin = new Thickness(0, 2, 0, 2),
                        Child = rowGrid,
                    };

                    var entry = new ArrayRowEntry
                    {
                        Check = chk,
                        RowBorder = rowBorder,
                        Label = itemLabel,
                    };

                    var btnRemove = new UiButton
                    {
                        Content = "×",
                        Appearance = ControlAppearance.Transparent,
                        Padding = new Thickness(8, 2, 8, 2),
                        ToolTip = "Remover item",
                    };
                    btnRemove.Click += (_, _) =>
                    {
                        entries.Remove(entry);
                        listPanel.Children.Remove(rowBorder);
                        RefreshCounter();
                        OnFieldChanged();
                    };
                    Grid.SetColumn(btnRemove, 1);
                    rowGrid.Children.Add(btnRemove);

                    entries.Add(entry);
                    listPanel.Children.Add(rowBorder);
                }

                if (defaultVal is ResolvedDefault.List listDef)
                {
                    bool startChecked = listDef.Items.Count <= 10;
                    foreach (var item in listDef.Items)
                    {
                        AddItemRow(item, startChecked);
                    }
                    if (listDef.Items.Count > 8)
                    {
                        searchBox.Visibility = Visibility.Visible;
                    }
                }

                btnAll.Click += (_, _) =>
                {
                    foreach (var entry in entries) entry.Check.IsChecked = true;
                    RefreshCounter();
                };
                btnNone.Click += (_, _) =>
                {
                    foreach (var entry in entries) entry.Check.IsChecked = false;
                    RefreshCounter();
                };

                var addGrid = new Grid { Margin = new Thickness(0, 6, 0, 0) };
                addGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
                addGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });

                var addInput = new UiTextBox
                {
                    PlaceholderText = "Adicionar item e pressionar Enter...",
                    Margin = new Thickness(0, 0, 6, 0),
                };
                Grid.SetColumn(addInput, 0);

                void CommitNewItem()
                {
                    var trimmed = addInput.Text.Trim();
                    if (!string.IsNullOrEmpty(trimmed))
                    {
                        AddItemRow(trimmed, true);
                        addInput.Text = string.Empty;
                        RefreshCounter();
                        OnFieldChanged();
                    }
                }

                addInput.KeyDown += (_, e) =>
                {
                    if (e.Key == Key.Enter)
                    {
                        e.Handled = true;
                        CommitNewItem();
                    }
                };

                var btnAdd = new UiButton
                {
                    Content = "+",
                    Padding = new Thickness(14, 6, 14, 6),
                };
                btnAdd.Click += (_, _) => CommitNewItem();
                Grid.SetColumn(btnAdd, 1);

                addGrid.Children.Add(addInput);
                addGrid.Children.Add(btnAdd);
                cardStack.Children.Add(addGrid);

                RefreshCounter();
                card.Child = cardStack;
                wrapper.Children.Add(card);

                return new FieldBinding
                {
                    Name = name,
                    Title = title,
                    Required = required,
                    Kind = kind,
                    Container = wrapper,
                    ArrayEntries = entries,
                    ArrayListPanel = listPanel,
                    ArrayCounterText = counterText,
                    ArrayAddInput = addInput,
                    FocusTarget = addInput,
                };
            }
        }
    }

    private static FieldKind DetermineFieldKind(string name, SchemaProperty prop, UiOptions opts)
    {
        if (prop.EnumValues is { Count: > 0 })
        {
            return string.Equals(opts.Format, "radio", StringComparison.OrdinalIgnoreCase)
                ? FieldKind.Radio
                : FieldKind.Dropdown;
        }

        return prop.FieldType switch
        {
            "array" => FieldKind.ArrayChecklist,
            "boolean" => FieldKind.Boolean,
            "integer" => FieldKind.Integer,
            _ when string.Equals(prop.Format, "date", StringComparison.OrdinalIgnoreCase) => FieldKind.Date,
            _ when string.Equals(prop.Format, "time", StringComparison.OrdinalIgnoreCase) ||
                   name is "hora" or "hora_hoje" or "hora_saida" or "hora_retorno" => FieldKind.Time,
            _ when opts.Multi == true => FieldKind.TextArea,
            _ => FieldKind.Text,
        };
    }

    private Dictionary<string, string> CollectCurrentRawValues()
    {
        var map = new Dictionary<string, string>(StringComparer.Ordinal);
        foreach (var (name, binding) in _bindings)
        {
            string val = binding.Kind switch
            {
                FieldKind.Text or FieldKind.Integer or FieldKind.Time => binding.TextBox?.Text.Trim() ?? string.Empty,
                FieldKind.Date => SafeNormalizeDate(binding.TextBox?.Text.Trim() ?? string.Empty),
                FieldKind.TextArea => binding.TextBox?.Text.Trim() ?? string.Empty,
                FieldKind.Dropdown => binding.ComboBox?.SelectedItem as string ?? string.Empty,
                FieldKind.Radio => binding.RadioButtons?.FirstOrDefault(r => r.IsChecked == true)?.Content as string ?? string.Empty,
                FieldKind.Boolean => binding.CheckBox?.IsChecked == true ? "true" : "false",
                FieldKind.ArrayChecklist => CollectArrayValue(binding),
                _ => string.Empty,
            };
            map[name] = val;
        }
        return map;
    }

    private static string CollectArrayValue(FieldBinding binding)
    {
        var lines = (binding.ArrayEntries ?? new List<ArrayRowEntry>())
            .Where(e => e.Check.IsChecked == true && !string.IsNullOrWhiteSpace(e.Label))
            .Select(e => e.Label.Trim())
            .ToList();

        var pending = binding.ArrayAddInput?.Text.Trim();
        if (!string.IsNullOrEmpty(pending))
        {
            lines.Add(pending);
        }

        return string.Join("\n", lines);
    }

    private static string SafeNormalizeDate(string raw)
    {
        try
        {
            return FormValidator.NormalizeDateToIso(raw);
        }
        catch
        {
            return raw;
        }
    }

    private void OnFieldChanged()
    {
        ErrorBanner.Visibility = Visibility.Collapsed;
        UpdateVisibility();
    }

    private Dictionary<string, bool> ComputeVisibility()
    {
        var current = CollectCurrentRawValues();
        var vis = new Dictionary<string, bool>(StringComparer.Ordinal);
        foreach (var name in _loaded.FieldOrder)
        {
            vis[name] = RuleEngine.IsFieldVisible(name, _loaded.FieldRules, current);
        }
        return vis;
    }

    private void UpdateVisibility()
    {
        var visibility = ComputeVisibility();
        foreach (var (name, binding) in _bindings)
        {
            bool visible = !visibility.TryGetValue(name, out var v) || v;
            binding.Container.Visibility = visible ? Visibility.Visible : Visibility.Collapsed;
        }

        foreach (var (fe, el) in _elementContainers)
        {
            if (el.ElementType == "HorizontalLayout")
            {
                bool anyVisible = el.Elements.Any(child => IsElementTreeVisible(child, visibility));
                fe.Visibility = anyVisible ? Visibility.Visible : Visibility.Collapsed;
            }
        }

        UpdateOlaPreview();
    }

    private void UpdateOlaPreview()
    {
        if (_olaPreviewContainer is null || _olaPreviewBox is null)
        {
            return;
        }

        if (_bindings.TryGetValue("tipo", out var tipoBinding) &&
            tipoBinding.ComboBox?.SelectedItem is string selectedTipo &&
            OlaTemplateMap.TryGetValue(selectedTipo.Trim(), out var relPath))
        {
            var fullPath = System.IO.Path.Combine(_loaded.RepoRoot, "scripts", "textos", relPath.Replace('/', System.IO.Path.DirectorySeparatorChar));
            if (System.IO.File.Exists(fullPath))
            {
                var rawHtml = System.IO.File.ReadAllText(fullPath);
                var interpolated = _olaEnvStore?.InterpolateStr(rawHtml) ?? rawHtml;
                _olaPreviewBox.Text = ClipboardService.StripHtmlToPlainText(interpolated);
                _olaPreviewContainer.Visibility = Visibility.Visible;
                return;
            }
        }

        _olaPreviewContainer.Visibility = Visibility.Collapsed;
    }

    private static bool IsElementTreeVisible(UiElement el, IReadOnlyDictionary<string, bool> visibility)
    {
        if (!string.IsNullOrEmpty(el.Scope))
        {
            var fieldName = el.Scope.StartsWith("#/properties/", StringComparison.Ordinal)
                ? el.Scope["#/properties/".Length..]
                : el.Scope;
            return !visibility.TryGetValue(fieldName, out var v) || v;
        }
        return el.Elements.Any(child => IsElementTreeVisible(child, visibility));
    }

    private void FocusFirstVisibleControl()
    {
        var visibility = ComputeVisibility();
        foreach (var name in _loaded.FieldOrder)
        {
            if ((!visibility.TryGetValue(name, out var vis) || vis) &&
                _bindings.TryGetValue(name, out var binding) &&
                binding.FocusTarget is not null)
            {
                binding.FocusTarget.Focus();
                if (binding.FocusTarget is UiTextBox tb)
                {
                    tb.CaretIndex = tb.Text.Length;
                }
                break;
            }
        }
    }

    private void SubmitForm()
    {
        var visibility = ComputeVisibility();
        var values = CollectCurrentRawValues();

        foreach (var (name, visible) in visibility)
        {
            if (!visible)
            {
                values[name] = string.Empty;
            }
        }

        var error = FormValidator.ValidateSubmission(_loaded.FormName, _loaded.Config, values, visibility);
        if (error is not null)
        {
            TxtErrorBanner.Text = $"⚠ {error}";
            ErrorBanner.Visibility = Visibility.Visible;
            return;
        }

        RenderedOutput = OutputFormatter.FormatOutput(_loaded.Config, _loaded.FieldOrder, values, _jsonOutput);
        DialogResult = true;
        Close();
    }

    private void BtnSubmit_Click(object sender, RoutedEventArgs e) => SubmitForm();

    private void BtnCancel_Click(object sender, RoutedEventArgs e)
    {
        DialogResult = false;
        Close();
    }

    private void Window_PreviewKeyDown(object sender, KeyEventArgs e)
    {
        if (e.Key == Key.Escape)
        {
            e.Handled = true;
            DialogResult = false;
            Close();
        }
    }
}
