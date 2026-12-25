"""Logo and custom page styles."""

LOGO = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='28' height='28'%3E"
    "%3Cpath d='M3 26V14a11 11 0 0 1 22 0v12h-6V14a5 5 0 0 0-10 0v12z' fill='%231B6B43'/%3E%3C/svg%3E"
)

STYLE = """
<style>
[data-testid="stHeader"] { display: none; }
/* Background arches */
[data-testid="stAppViewContainer"] {
    background-image:
        url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 440 400' fill='none' stroke-width='44'%3E%3Cpath d='M22 400V240a198 198 0 0 1 396 0v160' stroke='%23F1F8F3'/%3E%3Cpath d='M94 400V240a126 126 0 0 1 252 0v160' stroke='%23E6F2EA'/%3E%3Cpath d='M166 400V240a54 54 0 0 1 108 0v160' stroke='%23F1F8F3'/%3E%3C/svg%3E"),
        url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 300 260' fill='none' stroke-width='44'%3E%3Cpath d='M22 260V150a128 128 0 0 1 256 0v110' stroke='%23F1F8F3'/%3E%3Cpath d='M94 260V150a56 56 0 0 1 112 0v110' stroke='%23E6F2EA'/%3E%3C/svg%3E");
    background-repeat: no-repeat;
    background-position: right -90px bottom, left -110px bottom;
    background-size: 300px auto, 220px auto;
}
[data-testid="stMainBlockContainer"] { padding: 24px 40px 64px; max-width: none; }

/* Header */
.brand { display: flex; align-items: center; gap: 10px; font-size: 22px; font-weight: 700; }
.brand img { width: 28px; height: 28px; }
.st-key-header { margin-bottom: 16px; }
.st-key-nav { gap: 8px 28px; }
.st-key-nav button { padding: 10px 0; min-height: 0; border-radius: 0; color: #1B6B43; }
.st-key-nav button p { font-size: 15px; }
.st-key-nav button:disabled { color: #56665C; }
.st-key-nav [class*="_current"] button { color: #1B6B43; border-bottom: 2px solid #1B6B43; }
.st-key-nav [class*="_current"] button p { font-weight: 600; }

/* Step layout */
.st-key-step1, .st-key-step2, .st-key-step3 { margin: 0 auto; }
.st-key-step1 { max-width: 752px; gap: 28px; padding-top: 24px; }
.st-key-step2 { max-width: 992px; gap: 20px; }
.st-key-step3 { max-width: 992px; gap: 52px; }

.intro h1 {
    margin: 0 0 12px; padding: 0; font-size: 38px; line-height: 1.15;
    font-weight: 600; letter-spacing: -0.02em;
}
.st-key-step1 .intro h1 { font-size: 44px; }
.intro p { margin: 0; font-size: 18px; line-height: 1.55; color: #56665C; max-width: 620px; }
.section { margin: 0; padding: 0; font-size: 20px; font-weight: 600; line-height: 1.3; }
.st-key-step2 .section { margin-top: 20px; }
.note { font-size: 15px; color: #56665C; }

/* Buttons */
.st-key-main button[kind="primary"] {
    min-height: 52px; padding: 0 32px; border-radius: 10px;
}
.st-key-main button[kind="primary"] p { font-size: 17px; font-weight: 600; }
.st-key-main button[kind="tertiary"] { color: #1B6B43; min-height: 44px; padding: 0; }
.st-key-main button[kind="tertiary"] p {
    font-size: 16px; font-weight: 500; text-decoration: underline;
}
.st-key-main button[kind="tertiary"]:hover { color: #124D30; }
.stButton button:focus-visible, .stDownloadButton button:focus-visible {
    outline: 3px solid #8CCBA6; outline-offset: 2px;
}

/* Reserves space for the loading text */
.st-key-status { min-height: 64px; scroll-margin-bottom: 24px; }

/* Step 1 */
.st-key-requirements label p { font-size: 15px; font-weight: 600; }
.st-key-requirements [data-testid="stTextAreaRootElement"] { border-radius: 12px; }
.st-key-requirements textarea { padding: 20px; font-size: 17px; line-height: 1.6; }
.st-key-example button {
    min-height: 44px; padding: 0 18px; border-radius: 22px;
    color: #1B6B43; border: 1px solid #B9D3C3; background: #FFFFFF;
}
.st-key-example button p { font-size: 15px; font-weight: 500; }
.st-key-example button[aria-checked="true"] { background: #DDEFE4; border-color: #B9D3C3; }
.st-key-example [role="radiogroup"] { gap: 10px; }

/* Step 2 */
.st-key-step2 [data-testid="stHorizontalBlock"] { row-gap: 20px; }
.st-key-review_actions { margin-top: 20px; }
.quality { display: flex; justify-content: space-between; align-items: baseline; font-size: 16px; font-weight: 600; }
.quality .value { font-size: 15px; color: #1B6B43; }
.quality .value.off { color: #56665C; }
.quality-help { font-size: 14px; color: #56665C; }
/* Hides the default slider numbers */
[data-testid="stSliderThumbValue"], [data-testid="stSliderTickBar"] { display: none; }
.stCheckbox label p { font-size: 16px; }

/* Step 3 */
.result { background: #E9F5ED; border-radius: 16px; padding: 40px; }
.result .lead { margin: 0 0 14px; font-size: 16px; font-weight: 500; color: #1B6B43; }
.result h1 {
    margin: 0 0 14px; padding: 0; font-size: 44px; line-height: 1.12;
    font-weight: 600; letter-spacing: -0.02em;
}
.result p { margin: 0; font-size: 18px; line-height: 1.55; max-width: 640px; }
.result .close-call { margin-top: 20px; font-size: 16px; color: #3F5247; }
.result strong { font-weight: 600; color: #15251C; }

.points { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 280px), 1fr)); gap: 32px 44px; }
.points ul { margin: 12px 0 0; padding-left: 20px; }
.points li { margin: 0 0 8px; padding: 0; font-size: 16px; line-height: 1.55; }

.bars { display: flex; flex-direction: column; gap: 14px; margin-top: 4px; }
.bar-label { display: flex; justify-content: space-between; margin-bottom: 5px; font-size: 15px; font-variant-numeric: tabular-nums; }
.bar-track { height: 10px; background: #EDF3EF; border-radius: 5px; }
.bar-track div { height: 10px; background: #8CBFA2; border-radius: 5px; }
.bar.first .bar-label span:first-child { font-weight: 600; }
.bar.first .bar-track div { background: #1B6B43; }

.others { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 380px), 1fr)); gap: 24px 56px; margin-top: 16px; }
.others h3 { margin: 0 0 4px; padding: 0; font-size: 16px; font-weight: 600; }
.others p { margin: 0; font-size: 16px; line-height: 1.55; color: #3F5247; }

@media (max-width: 640px) {
    [data-testid="stAppViewContainer"] { background-size: 200px auto, 0 0; }
    [data-testid="stMainBlockContainer"] { padding: 24px 20px 48px; }
    .result { padding: 28px 24px; }
}
</style>
"""
