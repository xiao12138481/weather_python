import multiprocessing

import requests
from bs4 import BeautifulSoup
from pyecharts.charts import Bar, Line, Pie, Radar, Tab, Page
from pyecharts import options as opts
import csv

# 目标URL
base_url = 'https://weather.cma.cn/'    # 替换为实际的URL
new_url = '/web/weather/N1520.html'

# 模拟浏览器请求头
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3'}

def find_city():
    response = requests.get(base_url + new_url, headers=headers)
    response.encoding = 'utf-8'
    # 检查请求是否成功
    if response.status_code == 200:
        # 使用BeautifulSoup解析HTML内容
        try:
            soup = BeautifulSoup(response.text, 'html.parser')
            dropdown_menu = soup.find('ul', class_='dropdown-menu station-select')
            links = dropdown_menu.find_all('a')
            href_list = [link['href'] for link in links]  # 可在其之后为进程分配
            return href_list
        except Exception as e:
            print(f"解析错误: {e}")
    else:
        print(f"请求失败，状态码: {response.status_code}")

def city_weather(href_list):
    # 发送HTTP请求获取网页内容
    weather = []
    for List in href_list:
        response = requests.get(base_url + List, headers=headers)
        response.encoding = 'utf-8'
        # 检查请求是否成功
        if response.status_code == 200:
            # 使用BeautifulSoup解析HTML内容
            soup = BeautifulSoup(response.text, 'html.parser')
            city_name = soup.find('ol', class_='breadcrumb mybreadcrumb').find_all('li')[3].text.strip()
            print(city_name)
            # 查找包含7天天气预报的div
            day_list = soup.find('div', id='dayList')

            # 遍历每一天的天气信息
            for day in day_list.find_all('div', class_='day'):
                day_weather_info = {}
                day_weather_info['city_name'] = city_name
                # 提取星期和日期
                date = day.find('br').next_sibling.strip()
                day_weather_info['date'] = date
                day_name = day.find('div', class_='day-item').text.strip().split('\n')[0]
                day_weather_info['day_name'] = day_name  # 提取天气图标
                # 提取天气描述
                day_weather = day.find('div', class_='day-item dayicon').find_next_sibling('div', class_='day-item').text.strip()
                day_weather_info['day_weather'] = day_weather
                night_weather = day.find('div', class_='day-item nighticon').find_next_sibling('div', class_='day-item').text.strip()
                day_weather_info['night_weather'] = night_weather
                # 提取风向
                day_wind = day.find('div', class_='day-item dayicon').find_next_sibling('div', class_='day-item').find_next_sibling('div', class_='day-item').text.strip()
                day_weather_info['day_wind'] = day_wind
                night_wind = day.find('div', class_='day-item nighticon').find_next_sibling('div', class_='day-item').find_next_sibling('div', class_='day-item').text.strip()
                day_weather_info['night_wind'] = night_wind
                # 提取温度
                temperature = day.find('div', class_='day-item bardiv').find('div', class_='bar').find('div', class_='high').text.strip()
                day_weather_info['temperature'] = temperature
                low_temperature = day.find('div', class_='day-item bardiv').find('div', class_='bar').find('div', class_='low').text.strip()
                day_weather_info['low_temperature'] = low_temperature
                # 打印天气信息
                print(f"{day_name}{date}")
                print(f"白天天气: {day_weather}, 白天温度: {temperature}")
                print(f"夜间天气: {night_weather}, 夜间温度: {low_temperature}")
                print(f"白天风向: {day_wind}, 夜间风向: {night_wind}")
                print("\n")
                print(day_weather_info)
                weather.append(day_weather_info)
        else:
            print(f"请求失败，状态码: {response.status_code}")
    return weather

def write_in(all_weather):
    with open("weather.csv", "w", newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(
            ["城市", "日期", "星期", "白天天气", "夜间天气", "白天风向", "夜间风向", "最高气温", "最低气温"])
        for weather_info in all_weather:
            writer.writerow([
                weather_info.get('city_name', ''),
                weather_info.get('date', ''),
                weather_info.get('day_name', ''),
                weather_info.get('day_weather', ''),
                weather_info.get('night_weather', ''),
                weather_info.get('day_wind', ''),
                weather_info.get('night_wind', ''),
                weather_info.get('temperature', ''),
                weather_info.get('low_temperature', '')
            ])

def visualize_trend(all_weather, city_name):
    city_data = [entry for entry in all_weather if entry['city_name'] == city_name]
    dates = [entry['date'] for entry in city_data]
    high_temps = [int(entry['temperature'].replace('℃', '')) for entry in city_data]
    low_temps = [int(entry['low_temperature'].replace('℃', '')) for entry in city_data]

    line = Line()
    line.add_xaxis(dates)
    line.add_yaxis("最高气温", high_temps, is_smooth=True, color="#FF0000")
    line.add_yaxis("最低气温", low_temps, is_smooth=True, color="#0000FF")
    line.set_global_opts(
        title_opts=opts.TitleOpts(title=f"{city_name} 温度变化趋势"),
        tooltip_opts=opts.TooltipOpts(trigger="axis"),
        xaxis_opts=opts.AxisOpts(type_="category", boundary_gap=False),
        yaxis_opts=opts.AxisOpts(type_="value")
    )
    line.set_series_opts(
        label_opts=opts.LabelOpts(is_show=False)
    )
    return line

def visualize_weather_distribution(all_weather, city_name):
    city_data = [entry for entry in all_weather if entry['city_name'] == city_name]
    weather_types = [entry['day_weather'] for entry in city_data]
    dates = [entry['date'] for entry in city_data]
    weather_dict = {}

    # 统计每个天气类型的日期列表
    for weather, date in zip(weather_types, dates):
        if weather in weather_dict:
            weather_dict[weather].append(date)
        else:
            weather_dict[weather] = [date]

    # 准备饼图的数据
    pie_data = []
    for weather, date_list in weather_dict.items():
        # 将日期列表转换为字符串
        date_str = ', '.join(date_list)
        pie_data.append((f"{weather}\n{date_str}", len(date_list)))

    # 创建饼图
    pie = Pie()
    pie.add(
        "",
        pie_data,
        radius=["40%", "75%"],
        label_opts=opts.LabelOpts(
            formatter="{b}: {c}天",
            position="outside"
        )
    )
    pie.set_global_opts(
        title_opts=opts.TitleOpts(title=f"{city_name} 天气类型分布"),
        legend_opts=opts.LegendOpts(orient="vertical", pos_top="15%", pos_left="2%")
    )
    return pie

def visualize_wind_direction(all_weather, city_name):
    city_data = [entry for entry in all_weather if entry['city_name'] == city_name]
    wind_directions = [entry['day_wind'] for entry in city_data]
    dates = [entry['date'] for entry in city_data]
    wind_dict = {}

    # 统计每个风向的日期列表
    for wind, date in zip(wind_directions, dates):
        if wind in wind_dict:
            wind_dict[wind].append(date)
        else:
            wind_dict[wind] = [date]

    # 准备雷达图的数据
    schema = []
    data = []
    for wind, date_list in wind_dict.items():
        # 将日期列表转换为字符串
        date_str = ', '.join(date_list)
        schema.append({"name": f"{wind}\n{date_str}", "max": len(date_list)})
        data.append(len(date_list))

    radar = Radar()
    radar.add_schema(schema=schema, shape="circle")
    radar.add(
        "风向分布",
        [data],
        color="#CD0000",
        symbol="none",
        label_opts=opts.LabelOpts(formatter="{b}: {c}天")
    )
    radar.set_global_opts(title_opts=opts.TitleOpts(title=f"{city_name} 风向分布"))
    return radar

def create_tab(all_weather):
    tab = Tab()
    cities = set([entry['city_name'] for entry in all_weather])

    for city in cities:
        # 温度变化趋势图表
        trend_chart = visualize_trend(all_weather, city)
        trend_chart.set_global_opts(
            title_opts=opts.TitleOpts(
                title=f"{city}温度变化趋势",
                pos_left="left",  # 将标题放在左侧
                # 使用地点名称作为副标题
            ),
            tooltip_opts=opts.TooltipOpts(trigger="axis"),
            xaxis_opts=opts.AxisOpts(type_="category", boundary_gap=False),
            yaxis_opts=opts.AxisOpts(type_="value")
        )

        # 天气类型分布图表
        distribution_chart = visualize_weather_distribution(all_weather, city)
        distribution_chart.set_global_opts(
            title_opts=opts.TitleOpts(
                title=f"{city}天气类型分布",
                pos_left="left",  # 将标题放在左侧
                # 使用地点名称作为副标题
            ),
            legend_opts=opts.LegendOpts(orient="vertical", pos_top="15%", pos_left="2%")
        )

        # 风向分布图表
        wind_chart = visualize_wind_direction(all_weather, city)
        wind_chart.set_global_opts(
            title_opts=opts.TitleOpts(
                title=f"{city}风向分布",
                pos_left="left",  # 将标题放在左侧
                # 使用地点名称作为副标题
            )
        )

        # 添加图表到标签页
        tab.add(trend_chart, f"{city} 温度变化分布")
        tab.add(distribution_chart, f"{city} 天气类型分布")
        tab.add(wind_chart, f"{city} 风向分布")

    tab.render("weather_dashboard.html")
    print("所有可视化图表已生成并保存为 weather_dashboard.html")


if __name__ == '__main__':
    # 获取城市列表
    city_list = find_city()

    # 检查是否成功获取城市列表
    if not city_list:
        print("未找到城市列表，程序终止。")
        exit()

    # 获取CPU核心数
    CPU_COUNT = multiprocessing.cpu_count()  # 本机为8

    # 创建进程池
    pool = multiprocessing.Pool(CPU_COUNT)

    # 将城市列表分成多个子列表，每个子列表包含与CPU核心数相同的元素
    all_city = [city_list[i:i + CPU_COUNT] for i in range(0, len(city_list), CPU_COUNT)]

    # 使用多进程处理每个子列表
    result = []
    for i in range(len(all_city)):  # 修改这里，只循环所有子列表的数量
        result.append(pool.apply_async(city_weather, args=(all_city[i],)))

    # 关闭进程池并等待所有进程完成
    pool.close()
    pool.join()

    # 收集所有结果
    all_weather = []
    for res in result:
        all_weather.extend(res.get())

    # 将结果写入CSV文件
    write_in(all_weather)

    # 可视化部分
    create_tab(all_weather)