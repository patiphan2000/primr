from typing import Literal

from selenium import webdriver

ASPECT_RATIOS = {
    '3:2': (3, 2),
    '4:3': (4, 3),
    '16:9': (16, 9),
}

def get_driver(
    url: str,
    aspect_ratio: Literal['3:2', '4:3', '16:9'] = '4:3',
    orientation: Literal['portrait', 'landscape'] = 'portrait',
    web_options: dict[str, bool] | None = None,
    headless: bool = False,
    target_short_side: int = 1080,  # e.g., 1080 -> 1080x1920 for 16:9 portrait
    record_viewport: tuple[int, int] | None = None
):
    web_options = web_options or {}

    # Calculate target aspect ratio
    rw, rh = ASPECT_RATIOS.get(aspect_ratio, (4, 3))
    if orientation.lower() == 'portrait':
        rw, rh = rh, rw

    # Set options
    options = webdriver.ChromeOptions()
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument("--remote-allow-origins=*")

    if web_options.get('hide-scrollbars'):
        options.add_argument("--hide-scrollbars")

    if headless:
        if record_viewport:
            css_w, css_h = record_viewport
            dpr = target_short_side / min(css_w, css_h)
        else:
            scale = target_short_side / min(rw, rh)
            css_w = (int(rw * scale) // 2) * 2
            css_h = (int(rh * scale) // 2) * 2
            dpr = 1.0

        options.add_argument("--headless=new")
        options.add_argument(f"--window-size={css_w},{css_h}")
        options.add_argument(f"--force-device-scale-factor={dpr}")
        options.add_argument("--high-dpi-support=1")
        options.add_argument("--mute-audio")
        options.add_argument("--disable-background-timer-throttling")
        options.add_argument("--disable-renderer-backgrounding")

        driver = webdriver.Chrome(options=options)
        driver.execute_cdp_cmd("Emulation.setDeviceMetricsOverride", {
            "width": css_w,
            "height": css_h,
            "deviceScaleFactor": dpr,
            "mobile": False,
        })
        driver.get(url)
        return driver

    # Headed mode (interactive recording): fit to usable monitor area
    options.add_argument(f"--app={url}")
    driver = webdriver.Chrome(options=options)

    avail_left, avail_top, avail_w, avail_h = driver.execute_script(
        """
        return [
            window.screen.availLeft || 0,
            window.screen.availTop || 0,
            window.screen.availWidth,
            window.screen.availHeight
        ];
        """
    )

    scale = min(avail_w / rw, avail_h / rh)
    width = min(int(rw * scale), avail_w)
    height = min(int(rh * scale), avail_h)

    pos_x = avail_left + (avail_w - width) // 2
    pos_y = avail_top + (avail_h - height) // 2

    driver.set_window_rect(x=pos_x, y=pos_y, width=width, height=height)

    return driver