def build_pie_chart(data: list[dict], name_key: str = "name", value_key: str = "value") -> dict:
    return {
        "tooltip": {"trigger": "item", "formatter": "{b}: ¥{c} ({d}%)"},
        "color": ["#409eff", "#10b981", "#f59e0b", "#722ed1", "#ef4444", "#06b6d4"],
        "series": [{
            "type": "pie",
            "radius": ["35%", "62%"],
            "center": ["50%", "50%"],
            "itemStyle": {"borderRadius": 4, "borderColor": "#fff", "borderWidth": 2},
            "label": {"formatter": "{b}\n{d}%", "fontSize": 11},
            "data": [
                {"name": item.get(name_key), "value": item.get(value_key, 0)}
                for item in data
            ],
        }],
    }


def build_line_chart(
    dates: list[str],
    values: list[float | int | None],
    series_name: str,
    value_prefix: str = "¥",
) -> dict:
    return {
        "tooltip": {"trigger": "axis"},
        "grid": {"left": 55, "right": 24, "top": 20, "bottom": 36},
        "xAxis": {"type": "category", "data": dates, "axisLabel": {"fontSize": 11}},
        "yAxis": {
            "type": "value",
            "axisLabel": {"formatter": f"{value_prefix}{{value}}"},
            "splitLine": {"lineStyle": {"color": "#f1f5f9"}},
        },
        "series": [{
            "name": series_name,
            "type": "line",
            "smooth": True,
            "symbol": "circle",
            "symbolSize": 6,
            "lineStyle": {"width": 3, "color": "#409eff"},
            "itemStyle": {"color": "#409eff"},
            "areaStyle": {
                "color": {
                    "type": "linear",
                    "x": 0,
                    "y": 0,
                    "x2": 0,
                    "y2": 1,
                    "colorStops": [
                        {"offset": 0, "color": "rgba(64,158,255,0.22)"},
                        {"offset": 1, "color": "rgba(64,158,255,0)"},
                    ],
                }
            },
            "data": values,
        }],
    }


def build_bar_chart(names: list[str], values: list[float | int], series_name: str) -> dict:
    return {
        "tooltip": {"trigger": "axis"},
        "grid": {"left": 55, "right": 24, "top": 20, "bottom": 46},
        "xAxis": {
            "type": "category",
            "data": names,
            "axisLabel": {"fontSize": 10, "rotate": 25},
        },
        "yAxis": {
            "type": "value",
            "splitLine": {"lineStyle": {"color": "#f1f5f9"}},
        },
        "series": [{
            "name": series_name,
            "type": "bar",
            "barWidth": 18,
            "itemStyle": {"color": "#409eff", "borderRadius": [5, 5, 0, 0]},
            "data": values,
        }],
    }


def build_pareto_chart(data: dict) -> dict:
    return {
        "tooltip": {"trigger": "axis"},
        "legend": {"data": ["销售额", "累计占比"], "bottom": 0},
        "grid": {"left": 55, "right": 45, "top": 20, "bottom": 58},
        "xAxis": {
            "type": "category",
            "data": data.get("product_names", []),
            "axisLabel": {"fontSize": 10, "rotate": 35},
        },
        "yAxis": [
            {"type": "value", "name": "销售额", "axisLabel": {"formatter": "¥{value}"}},
            {"type": "value", "name": "累计占比", "min": 0, "max": 100, "axisLabel": {"formatter": "{value}%"}},
        ],
        "series": [
            {
                "name": "销售额",
                "type": "bar",
                "data": data.get("amounts", []),
                "itemStyle": {"color": "#409eff", "borderRadius": [4, 4, 0, 0]},
                "barWidth": 16,
            },
            {
                "name": "累计占比",
                "type": "line",
                "yAxisIndex": 1,
                "data": data.get("cumulative_rates", []),
                "smooth": True,
                "symbol": "circle",
                "symbolSize": 5,
                "lineStyle": {"width": 3, "color": "#f59e0b"},
                "itemStyle": {"color": "#f59e0b"},
            },
        ],
    }


def build_forecast_chart(data: dict) -> dict:
    return {
        "tooltip": {"trigger": "axis"},
        "legend": {"data": ["历史销售额", "预测销售额"], "bottom": 0},
        "grid": {"left": 55, "right": 24, "top": 20, "bottom": 50},
        "xAxis": {
            "type": "category",
            "data": data.get("combined_dates", []),
            "axisLabel": {"fontSize": 10, "rotate": 30},
        },
        "yAxis": {
            "type": "value",
            "axisLabel": {"formatter": "¥{value}"},
            "splitLine": {"lineStyle": {"color": "#f1f5f9"}},
        },
        "series": [
            {
                "name": "历史销售额",
                "type": "line",
                "smooth": True,
                "data": data.get("actual_series", []),
                "lineStyle": {"width": 3, "color": "#409eff"},
                "itemStyle": {"color": "#409eff"},
                "symbol": "circle",
                "symbolSize": 5,
            },
            {
                "name": "预测销售额",
                "type": "line",
                "smooth": True,
                "data": data.get("forecast_series", []),
                "lineStyle": {"width": 3, "type": "dashed", "color": "#f59e0b"},
                "itemStyle": {"color": "#f59e0b"},
                "symbol": "circle",
                "symbolSize": 5,
            },
        ],
    }
