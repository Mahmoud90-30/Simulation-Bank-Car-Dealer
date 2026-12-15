"""Small reusable charts for the GUI and report image exports."""

from pathlib import Path
from typing import Dict, Iterable


def _bounds(canvas, width: int, height: int):
    return (width * 0.15, height * 0.16, width * 0.95, height * 0.82)


def _axis_tick(value: float) -> str:
    """Format chart ticks as readable fixed-point values, including currency."""
    if abs(value) >= 1000:
        return f"{value:,.0f}"
    if abs(value) >= 100:
        return f"{value:.0f}"
    if abs(value) >= 10:
        return f"{value:.1f}"
    return f"{value:.2f}".rstrip("0").rstrip(".")


def draw_canvas_chart(canvas, chart: Dict) -> None:
    """Draw a labeled bar or line chart using Tkinter's built-in canvas."""
    canvas.delete("all")
    width = max(canvas.winfo_width(), 360)
    height = max(canvas.winfo_height(), 250)
    left, top, right, bottom = _bounds(canvas, width, height)
    title = chart["title"]
    canvas.create_text(width / 2, 16, text=title, font=("Segoe UI", 10, "bold"))
    canvas.create_line(left, top, left, bottom, fill="#586174", width=1)
    canvas.create_line(left, bottom, right, bottom, fill="#586174", width=1)
    values = [float(v) for series in chart["series"] for v in series["values"]]
    ranges = [float(value) + sign * float(error)
              for series in chart["series"]
              for value, error in zip(series["values"], series.get("errors", [0] * len(series["values"])))
              for sign in (-1, 1)]
    maximum = max([*values, *ranges], default=1.0)
    minimum = min(0.0, min([*values, *ranges], default=0.0))
    if chart.get("type") == "line":
        minimum = min([*values, *ranges], default=0.0)
    span = maximum - minimum or 1.0
    for tick in range(5):
        ratio = tick / 4
        y = bottom - ratio * (bottom - top)
        tick_value = minimum + ratio * span
        canvas.create_line(left, y, right, y, fill="#e2e6ed")
        canvas.create_text(left - 4, y, text=_axis_tick(tick_value), anchor="e",
                           font=("Segoe UI", 7), fill="#566070")
    labels = chart["labels"]
    count = max(1, len(labels))
    colors = ("#2864a5", "#e58a2b", "#4d956d", "#9467bd")
    plot_width = right - left
    if chart.get("type") == "line":
        for series_index, series in enumerate(chart["series"]):
            points = []
            for index, value in enumerate(series["values"]):
                x = left + ((index + 0.5) / count) * plot_width
                y = bottom - ((value - minimum) / span) * (bottom - top)
                points.extend((x, y))
                canvas.create_oval(x - 2, y - 2, x + 2, y + 2,
                                   fill=colors[series_index % len(colors)], outline="")
                errors = series.get("errors", [])
                if index < len(errors):
                    error = float(errors[index])
                    y_high = bottom - ((value + error - minimum) / span) * (bottom - top)
                    y_low = bottom - ((value - error - minimum) / span) * (bottom - top)
                    canvas.create_line(x, y_high, x, y_low,
                                       fill=colors[series_index % len(colors)], width=1)
                    canvas.create_line(x - 3, y_high, x + 3, y_high,
                                       fill=colors[series_index % len(colors)], width=1)
                    canvas.create_line(x - 3, y_low, x + 3, y_low,
                                       fill=colors[series_index % len(colors)], width=1)
                if len(labels) <= 16:
                    canvas.create_text(x, bottom + 12, text=str(labels[index]),
                                       font=("Segoe UI", 7))
            if len(points) >= 4:
                canvas.create_line(*points, fill=colors[series_index % len(colors)], width=2)
            canvas.create_text(right - 10, top + 10 + 13 * series_index,
                               text=series["name"], anchor="e",
                               fill=colors[series_index % len(colors)],
                               font=("Segoe UI", 7))
    else:
        series_count = max(1, len(chart["series"]))
        group_width = plot_width / count
        bar_width = min(26, group_width * 0.72 / series_count)
        for series_index, series in enumerate(chart["series"]):
            for index, value in enumerate(series["values"]):
                center = left + (index + 0.5) * group_width
                x = center + (series_index - (series_count - 1) / 2) * bar_width
                y = bottom - ((value - minimum) / span) * (bottom - top)
                zero_y = bottom - ((0 - minimum) / span) * (bottom - top)
                canvas.create_rectangle(x - bar_width * 0.42, min(y, zero_y),
                                        x + bar_width * 0.42, max(y, zero_y),
                                        fill=colors[series_index % len(colors)], outline="")
                errors = series.get("errors", [])
                if index < len(errors):
                    error = float(errors[index])
                    y_high = bottom - ((value + error - minimum) / span) * (bottom - top)
                    y_low = bottom - ((value - error - minimum) / span) * (bottom - top)
                    canvas.create_line(x, y_high, x, y_low, fill="#283140", width=1)
                    canvas.create_line(x - 3, y_high, x + 3, y_high, fill="#283140", width=1)
                    canvas.create_line(x - 3, y_low, x + 3, y_low, fill="#283140", width=1)
                if count <= 12:
                    canvas.create_text(x, y - 7, text=f"{value:.2g}",
                                       font=("Segoe UI", 7), fill="#283140")
        for index, label in enumerate(labels):
            x = left + (index + 0.5) * group_width
            canvas.create_text(x, bottom + 12, text=str(label),
                               font=("Segoe UI", 7), width=group_width)
        for series_index, series in enumerate(chart["series"]):
            canvas.create_rectangle(left + series_index * 76, height - 16,
                                    left + 9 + series_index * 76, height - 8,
                                    fill=colors[series_index % len(colors)], outline="")
            canvas.create_text(left + 12 + series_index * 76, height - 12,
                               text=series["name"], anchor="w", font=("Segoe UI", 7))
    if chart.get("ylabel"):
        canvas.create_text(10, height / 2, text=chart["ylabel"], angle=90,
                           font=("Segoe UI", 7))
    canvas.create_text((left + right) / 2, height - 3,
                       text=chart.get("xlabel", ""), font=("Segoe UI", 7))


def save_dashboard(charts: Iterable[Dict], output_path: Path) -> None:
    """Write a readable two-column PNG dashboard from chart specifications."""
    from PIL import Image, ImageDraw, ImageFont

    chart_rows = list(charts)
    width, chart_height, columns = 1440, 380, 2
    rows = (len(chart_rows) + columns - 1) // columns
    image = Image.new("RGB", (width, rows * chart_height), "white")
    draw = ImageDraw.Draw(image)
    try:
        title_font = ImageFont.truetype("arial.ttf", 18)
        text_font = ImageFont.truetype("arial.ttf", 12)
    except OSError:
        title_font = text_font = ImageFont.load_default()
    colors = ("#2864a5", "#e58a2b", "#4d956d", "#9467bd")
    for chart_index, chart in enumerate(chart_rows):
        col, row = chart_index % columns, chart_index // columns
        x0, y0 = col * (width // columns), row * chart_height
        x1, y1 = x0 + width // columns, y0 + chart_height
        left, right, top, bottom = x0 + 76, x1 - 28, y0 + 56, y1 - 58
        draw.text((x0 + 20, y0 + 16), chart["title"], fill="#202a38", font=title_font)
        values = [float(v) for series in chart["series"] for v in series["values"]]
        ranges = [float(value) + sign * float(error)
                  for series in chart["series"]
                  for value, error in zip(series["values"], series.get("errors", [0] * len(series["values"])))
                  for sign in (-1, 1)]
        maximum = max([*values, *ranges], default=1.0)
        minimum = min(0.0, min([*values, *ranges], default=0.0))
        if chart.get("type") == "line":
            minimum = min([*values, *ranges], default=0.0)
        span = maximum - minimum or 1.0
        for tick in range(5):
            ratio = tick / 4
            y = bottom - ratio * (bottom - top)
            draw.line((left, y, right, y), fill="#e2e6ed", width=1)
            draw.text((x0 + 12, y - 7), _axis_tick(minimum + ratio * span),
                      fill="#566070", font=text_font)
        draw.line((left, top, left, bottom), fill="#586174", width=2)
        draw.line((left, bottom, right, bottom), fill="#586174", width=2)
        labels = chart["labels"]
        count = max(1, len(labels))
        group_width = (right - left) / count
        if chart.get("type") == "line":
            for series_index, series in enumerate(chart["series"]):
                points = []
                for index, value in enumerate(series["values"]):
                    x = left + (index + 0.5) * group_width
                    y = bottom - ((value - minimum) / span) * (bottom - top)
                    points.append((x, y))
                    errors = series.get("errors", [])
                    if index < len(errors):
                        error = float(errors[index])
                        y_high = bottom - ((value + error - minimum) / span) * (bottom - top)
                        y_low = bottom - ((value - error - minimum) / span) * (bottom - top)
                        draw.line((x, y_high, x, y_low), fill=colors[series_index % len(colors)], width=2)
                        draw.line((x - 4, y_high, x + 4, y_high), fill=colors[series_index % len(colors)], width=2)
                        draw.line((x - 4, y_low, x + 4, y_low), fill=colors[series_index % len(colors)], width=2)
                    draw.ellipse((x - 3, y - 3, x + 3, y + 3),
                                 fill=colors[series_index % len(colors)])
                    label_step = max(1, (count + 9) // 10)
                    if count <= 24 and index % label_step == 0:
                        draw.text((x - 12, bottom + 8), str(labels[index]),
                                  fill="#566070", font=text_font)
                if len(points) > 1:
                    draw.line(points, fill=colors[series_index % len(colors)], width=3)
        else:
            series_count = max(1, len(chart["series"]))
            bar_width = min(32, group_width * 0.72 / series_count)
            for series_index, series in enumerate(chart["series"]):
                for index, value in enumerate(series["values"]):
                    center = left + (index + 0.5) * group_width
                    x = center + (series_index - (series_count - 1) / 2) * bar_width
                    y = bottom - ((value - minimum) / span) * (bottom - top)
                    zero_y = bottom - ((0 - minimum) / span) * (bottom - top)
                    draw.rectangle((x - bar_width * 0.43, min(y, zero_y),
                                    x + bar_width * 0.43, max(y, zero_y)),
                                   fill=colors[series_index % len(colors)])
                    errors = series.get("errors", [])
                    if index < len(errors):
                        error = float(errors[index])
                        y_high = bottom - ((value + error - minimum) / span) * (bottom - top)
                        y_low = bottom - ((value - error - minimum) / span) * (bottom - top)
                        draw.line((x, y_high, x, y_low), fill="#283140", width=2)
                        draw.line((x - 4, y_high, x + 4, y_high), fill="#283140", width=2)
                        draw.line((x - 4, y_low, x + 4, y_low), fill="#283140", width=2)
                    if count <= 14:
                        draw.text((x - 12, y - 18), f"{value:.2g}",
                                  fill="#283140", font=text_font)
                    if series_index == 0:
                        draw.text((center - 18, bottom + 8), str(labels[index]),
                                  fill="#566070", font=text_font)
        legend_x = left
        legend_y = y1 - 22
        for series_index, series in enumerate(chart["series"]):
            draw.rectangle((legend_x, legend_y, legend_x + 10, legend_y + 10),
                           fill=colors[series_index % len(colors)])
            draw.text((legend_x + 14, legend_y - 2), series["name"],
                      fill="#566070", font=text_font)
            legend_x += 125
        draw.text((left, y0 + 39), chart.get("ylabel", ""),
                  fill="#566070", font=text_font)
        draw.text(((left + right) / 2, y1 - 8), chart.get("xlabel", ""),
                  fill="#566070", font=text_font)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path)
