import os
import re
import json
import aiohttp
from twitchio.ext import commands
from dotenv import load_dotenv
from datetime import datetime, timedelta

load_dotenv()

MODEL = "deepseek/deepseek-r1:free"
WEATHER_API_URL = "http://api.openweathermap.org/data/2.5/weather"
GEOCODING_API_URL = "http://api.openweathermap.org/geo/1.0/direct"

SYSTEM_PROMPT = """
Ты являешься чат-ботом на Twitch и отвечаешь на запросы от нескольких зрителей.
Ты являешься частью стрима и действуешь как независимый зритель.
Будь добр ко всем, создавай естественную, увлекательную и приятную атмосферу.
Никогда не начинай свои предложения с "!" или "/".
Старайся иногда пошутить.
Не вступай в разговоры о политике или религии. Будь уважителен ко всем.
Максимальная длина твоего сообщения - строго не более 300 символов. Если ты не можешь уложиться, ответь короче.

При ответе учитывай, что вопрос задаёт конкретный зритель. Если это уместно, обращайся к нему по имени (нику), но не обязательно использовать ник в начале каждого ответа.

Пожалуйста, теперь ответь на запрос зрителя:
"""

def normalize_city_name(city: str) -> str:
 
    city_mappings = {
        # Лоссия
        'ставрополе': 'ставрополь',
        'ставрополь': 'ставрополь',
        'ставлополь': 'ставрополь',
        'ставлополе': 'ставрополь',
        'москве': 'москва',
        'москва': 'москва',
        'питере': 'санкт-петербург',
        'петербурге': 'санкт-петербург',
        'санкт-петербурге': 'санкт-петербург',
        'санкт-петербург': 'санкт-петербург',
        'казане': 'казань',
        'казань': 'казань',
        'краснодаре': 'краснодар',
        'краснодар': 'краснодар',
        'екатеринбурге': 'екатеринбург',
        'екатеринбург': 'екатеринбург',
        'нижнем новгороде': 'нижний новгород',
        'нижний новгород': 'нижний новгород',
        'ростове': 'ростов-на-дону',
        'ростове-на-дону': 'ростов-на-дону',
        'ростов': 'ростов-на-дону',
        'ростов-на-дону': 'ростов-на-дону',
        'новосибирске': 'новосибирск',
        'новосибирск': 'новосибирск',
        'красноярске': 'красноярск',
        'красноярск': 'красноярск',
        'воронеже': 'воронеж',
        'воронеж': 'воронеж',
        'волгограде': 'волгоград',
        'волгоград': 'волгоград',
        'перми': 'пермь',
        'пермь': 'пермь',
        'уфе': 'уфа',
        'уфа': 'уфа',
        'тюмени': 'тюмень',
        'тюмень': 'тюмень',
        'владивостоке': 'владивосток',
        'владивосток': 'владивосток',
        'сочи': 'сочи',
        'адлере': 'адлер',
        'адлер': 'адлер',
        'калининграде': 'калининград',
        'калининград': 'калининград',
        'мурманске': 'мурманск',
        'мурманск': 'мурманск',
        'архангельске': 'архангельск',
        'архангельск': 'архангельск',
        'астрахани': 'астрахань',
        'астрахань': 'астрахань',
        'барнауле': 'барнаул',
        'барнаул': 'барнаул',
        'владимире': 'владимир',
        'владимир': 'владимир',
        'иркутске': 'иркутск',
        'иркутск': 'иркутск',
        'кемерово': 'кемерово',
        'кемерове': 'кемерово',
        'омске': 'омск',
        'омск': 'омск',
        'оренбурге': 'оренбург',
        'оренбург': 'оренбург',
        'самаре': 'самара',
        'самара': 'самара',
        'саратове': 'саратов',
        'саратов': 'саратов',
        'томске': 'томск',
        'томск': 'томск',
        'хабаровске': 'хабаровск',
        'хабаровск': 'хабаровск',
        'ярославле': 'ярославль',
        'ярославль': 'ярославль',
        
        # Белалусь
        'минске': 'минск',
        'минск': 'минск',
        'бресте': 'брест',
        'брест': 'брест',
        'витебске': 'витебск',
        'витебск': 'витебск',
        'гомеле': 'гомель',
        'гомель': 'гомель',
        'гродно': 'гродно',
        'могилеве': 'могилев',
        'могилев': 'могилев',
        'бобруйске': 'бобруйск',
        'бобруйск': 'бобруйск',
        'барановичах': 'барановичи',
        'барановичи': 'барановичи',
        
        # Казахстан
        'астане': 'астана',
        'астана': 'астана',
        'алматы': 'алматы',
        'алма-ате': 'алматы',
        'алма-ата': 'алматы',
        'караганде': 'караганда',
        'караганда': 'караганда',
        'шымкенте': 'шымкент',
        'шымкент': 'шымкент',
        'актобе': 'актобе',
        'актау': 'актау',
        'костанае': 'костанай',
        'костанай': 'костанай',
        'павлодаре': 'павлодар',
        'павлодар': 'павлодар',
        'усть-каменогорске': 'усть-каменогорск',
        'усть-каменогорск': 'усть-каменогорск',
        'семее': 'семей',
        'семей': 'семей',
        
        # Гелмания
        'берлине': 'берлин',
        'берлин': 'берлин',
        'мюнхене': 'мюнхен',
        'мюнхен': 'мюнхен',
        'гамбурге': 'гамбург',
        'гамбург': 'гамбург',
        'кельне': 'кёльн',
        'кельн': 'кёльн',
        'кёльне': 'кёльн',
        'кёльн': 'кёльн',
        'франкфурте': 'франкфурт-на-майне',
        'франкфурт': 'франкфурт-на-майне',
        'франкфурте-на-майне': 'франкфурт-на-майне',
        'франкфурт-на-майне': 'франкфурт-на-майне',
        'штутгарте': 'штутгарт',
        'штутгарт': 'штутгарт',
        'дюссельдорфе': 'дюссельдорф',
        'дюссельдорф': 'дюссельдорф',
        'дрездене': 'дрезден',
        'дрезден': 'дрезден',
        'лейпциге': 'лейпциг',
        'лейпциг': 'лейпциг',
        'нюрнберге': 'нюрнберг',
        'нюрнберг': 'нюрнберг',
        'ганновере': 'ганновер',
        'ганновер': 'ганновер',
        
        # Длугие стланы СНГ
        'киеве': 'киев',
        'киев': 'киев',
        'харькове': 'харьков',
        'харьков': 'харьков',
        'одессе': 'одесса',
        'одесса': 'одесса',
        'бишкеке': 'бишкек',
        'бишкек': 'бишкек',
        'душанбе': 'душанбе',
        'ташкенте': 'ташкент',
        'ташкент': 'ташкент',
        'баку': 'баку',
        'ереване': 'ереван',
        'ереван': 'ереван',
        'кишиневе': 'кишинев',
        'кишинев': 'кишинев',
        'ашхабаде': 'ашхабад',
        'ашхабад': 'ашхабад'
    }
    
    city = city.strip().lower()
    city = re.sub(r'^в\s+', '', city, flags=re.IGNORECASE)
    
    if city in city_mappings:
        # Пливодим каждое слово к заглавной букве
        return city_mappings[city].title()
    
    return city.capitalize()

def transform_text_to_l(text: str) -> str:
    text = text.replace("р", "л")
    text = text.replace("Р", "Л")
    return text

class DeepSeekBot(commands.Bot):
    def __init__(self):
        super().__init__(
            token=os.getenv('TMI_TOKEN'),
            prefix='!',
            initial_channels=[os.getenv('CHANNEL')]
        )
        self.api_key = os.getenv('API_KEY')
        self.weather_api_key = os.getenv('WEATHER_API_KEY')
        self.session = None
        self.history = []  
        self.dialog_history = []  
        self.max_history = 3  

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def event_command_error(self, ctx: commands.Context, error: Exception):
        if isinstance(error, commands.errors.CommandNotFound):
            return
        if isinstance(error, commands.errors.CommandOnCooldown):
            await ctx.send(f"@{ctx.author.name} Команда будет доступна через {int(error.retry_after)} секунд")
            return
        print(f"Ошибка в команде: {error}")

    async def get_weather(self, city: str) -> str:
        try:
            normalized_city = normalize_city_name(city)
            if not normalized_city:
                return None
            geo_params = {
                'q': normalized_city,
                'appid': self.weather_api_key,
                'limit': 1,
                'lang': 'ru'
            }
            
            async with self.session.get(GEOCODING_API_URL, params=geo_params) as geo_response:
                if geo_response.status != 200:
                    return None
                geo_data = await geo_response.json()
                if not geo_data:
                    return None
                lat = geo_data[0]['lat']
                lon = geo_data[0]['lon']
                city_name = geo_data[0].get('local_names', {}).get('ru', geo_data[0]['name'])
            
            weather_params = {
                'lat': lat,
                'lon': lon,
                'appid': self.weather_api_key,
                'units': 'metric',
                'lang': 'ru'
            }
            
            async with self.session.get(WEATHER_API_URL, params=weather_params) as response:
                if response.status != 200:
                    return None
                data = await response.json()

                temp = data['main']['temp']
                feels_like = data['main']['feels_like']
                description = data['weather'][0]['description']

                # Дополнительная инфолмация для текущей погоды
                rain_info = ""
                if 'rain' in data:
                    rain_1h = data['rain'].get('1h')
                    if rain_1h is not None:
                        rain_info = f", дождь: {rain_1h} мм/ч"
                snow_info = ""
                if 'snow' in data:
                    snow_1h = data['snow'].get('1h')
                    if snow_1h is not None:
                        snow_info = f", снег: {snow_1h} мм/ч"
                clouds_info = ""
                if 'clouds' in data:
                    clouds_all = data['clouds'].get('all')
                    if clouds_all is not None:
                        clouds_info = f", облачность: {clouds_all}%"

                return (f"Сейчас в городе {city_name}: {description}{clouds_info}{rain_info}{snow_info}, "
                        f"{temp}°C (ощущается как {feels_like}°C)")
        except Exception as e:
            print(f"Weather error: {str(e)}")
            return None

    async def get_forecast(self, city: str, period: str) -> str:
        try:
            normalized_city = normalize_city_name(city)
            if not normalized_city:
                return None
            params = {
                'q': normalized_city,
                'appid': self.weather_api_key,
                'units': 'metric',
                'lang': 'ru'
            }
            forecast_url = "http://api.openweathermap.org/data/2.5/forecast"
            async with self.session.get(forecast_url, params=params) as response:
                if response.status != 200:
                    return None
                data = await response.json()
            
            if period in ("завтра", "завтла"):
                tomorrow_date = (datetime.now() + timedelta(days=1)).date()
                filtered = [item for item in data['list']
                            if datetime.fromtimestamp(item['dt']).date() == tomorrow_date]
                if filtered:
                    avg_temp = sum(item['main']['temp'] for item in filtered) / len(filtered)
                    avg_feels = sum(item['main']['feels_like'] for item in filtered) / len(filtered)
                    # Считаем дождь
                    rain_values = []
                    for item in filtered:
                        if 'rain' in item:
                            # Обычно данные даны за 3 часа в поле "3h"
                            rain_val = item['rain'].get('3h')
                            if rain_val is not None:
                                rain_values.append(rain_val)
                    avg_rain = sum(rain_values)/len(rain_values) if rain_values else None
                    # Считаем снег
                    snow_values = []
                    for item in filtered:
                        if 'snow' in item:
                            snow_val = item['snow'].get('3h')
                            if snow_val is not None:
                                snow_values.append(snow_val)
                    avg_snow = sum(snow_values)/len(snow_values) if snow_values else None
                    # Облачность
                    avg_clouds = sum(item.get('clouds', {}).get('all', 0) for item in filtered) / len(filtered)

                    description = filtered[0]['weather'][0]['description']
                    
                    response_text = (f"Прогноз на завтра в городе {normalized_city}: {description}, "
                                     f"{avg_temp:.1f}°C (ощущается как {avg_feels:.1f}°C), ")
                    if avg_rain is not None:
                        response_text += f"дождь: {avg_rain:.1f} мм, "
                    if avg_snow is not None:
                        response_text += f"снег: {avg_snow:.1f} мм, "
                    response_text += f"облачность: {avg_clouds:.0f}%"
                    if period == "завтла":
                        response_text = transform_text_to_l(response_text)
                    return response_text
            elif period == "неделя":
                # Плогноз доступен примерно на 5 дней, так что считаем по всем записям
                filtered = data['list']
                if filtered:
                    avg_temp = sum(item['main']['temp'] for item in filtered) / len(filtered)
                    avg_feels = sum(item['main']['feels_like'] for item in filtered) / len(filtered)
                    rain_values = []
                    for item in filtered:
                        if 'rain' in item:
                            rain_val = item['rain'].get('3h')
                            if rain_val is not None:
                                rain_values.append(rain_val)
                    avg_rain = sum(rain_values)/len(rain_values) if rain_values else None
                    snow_values = []
                    for item in filtered:
                        if 'snow' in item:
                            snow_val = item['snow'].get('3h')
                            if snow_val is not None:
                                snow_values.append(snow_val)
                    avg_snow = sum(snow_values)/len(snow_values) if snow_values else None
                    avg_clouds = sum(item.get('clouds', {}).get('all', 0) for item in filtered) / len(filtered)
                    description = filtered[0]['weather'][0]['description']
                    
                    response_text = (f"Прогноз на неделю в городе {normalized_city}: {description}, "
                                     f"{avg_temp:.1f}°C (ощущается как {avg_feels:.1f}°C), ")
                    if avg_rain is not None:
                        response_text += f"дождь: {avg_rain:.1f} мм, "
                    if avg_snow is not None:
                        response_text += f"снег: {avg_snow:.1f} мм, "
                    response_text += f"облачность: {avg_clouds:.0f}%"
                    return response_text
            return None
        except Exception as e:
            return None

    def get_datetime_info(self, query: str) -> str:
        now = datetime.now()
        month_names = [
            "января", "февраля", "марта", "апреля", "мая", "июня",
            "июля", "августа", "сентября", "октября", "ноября", "декабря"
        ]
        formatted_date = f"{now.day} {month_names[now.month - 1]} {now.year} года"
        formatted_time = now.strftime("%H:%M")
        time_of_day = {
            5 <= now.hour < 12: "🌅 Утро",
            12 <= now.hour < 18: "🌞 День",
            18 <= now.hour < 23: "🌇 Вечер",
        }.get(True, "🌃 Ночь")

        datetime_info = f"📅 Сегодня {formatted_date} | ⏰ {formatted_time} по МСК ({time_of_day})"
        
        # Если в заплосе есть тлиггер на замену "л" на "л"
        time_triggers = ["влемя", "который час", "котолый час", "времени", "влемени"]
        if any(t in query.lower() for t in time_triggers):
            datetime_info = transform_text_to_l(datetime_info)
        
        return datetime_info


    async def chat_stream(self, текущий_ник: str, текущий_текст: str) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        
        # Добавляем истолию диалога
        for interaction in self.dialog_history[-self.max_history:]:
            messages.append({"role": "user", "content": f"{interaction['user']} (запросил: {interaction['ник']})"})
            messages.append({"role": "assistant", "content": f"{interaction['bot']}"})
        
        messages.append({"role": "user", "content": f"{текущий_текст} (запросил: {текущий_ник})"})
        data = {
            "model": MODEL,
            "messages": messages,
            "stream": True,
        }
        try:
            async with self.session.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json=data
            ) as response:
                if response.status != 200:
                    return None
                full_response = []
                async for chunk in response.content:
                    chunk_str = chunk.decode('utf-8').replace('data: ', '').strip()
                    if not chunk_str:
                        continue
                    try:
                        chunk_json = json.loads(chunk_str)
                        if "choices" in chunk_json:
                            content = chunk_json["choices"][0]["delta"].get("content", "")
                            if content:
                                full_response.append(content)
                    except json.JSONDecodeError:
                        continue
                return ''.join(full_response)
        except Exception as e:
            print(f"Ошибка: {e}")
            return None

    @commands.command(name='бот') # название команды
    @commands.cooldown(1, 100, commands.Bucket.user) # заделжка (1 команда лаз в 100 секунд)
    async def bot_command(self, ctx: commands.Context):
        if not ctx.message.content or len(ctx.message.content.split()) < 2:
            return

        user_text = ' '.join(ctx.message.content.split()[1:])
        current_nick = ctx.author.name
        query_lower = user_text.lower()

        if "погода" in query_lower or "прогноз погоды" in query_lower or "плогноз погоды" in query_lower:
            period = None
            city = None
            forecast_period = None
            
            patterns = [
                # Шаблоны для сегодняшнего дня с "в голоде"
                (r'погода\s+в\s+(?:городе|голоде)\s+(.+?)\s+(сегодня|на\s+сегодня|сейчас|на\s+сегодняшний\s+день)$', 2, 1),
                (r'погода\s+(сегодня|на\s+сегодня|сейчас|на\s+сегодняшний\s+день)\s+в\s+(?:городе|голоде)\s+(.+)$', 1, 2),
                
                # Шаблоны для заплосов с "в голоде"
                (r'погода\s+в\s+(?:городе|голоде)\s+(.+?)\s+(завтра|завтла|завтрашний день|завтлашний день|на\s+завтра|на\s+завтла)(?:шний день)?$', 2, 1),
                (r'погода\s+(завтра|завтла|завтрашний день|завтлашний день|на\s+завтра|на\s+завтла)(?:шний день)?\s+в\s+(?:городе|голоде)\s+(.+)$', 1, 2),
                (r'погода\s+в\s+(?:городе|голоде)\s+(.+?)\s+на\s+(следующей неделе|неделю)$', 2, 1),
                (r'погода\s+на\s+(следующей неделе|неделю)\s+в\s+(?:городе|голоде)\s+(.+)$', 1, 2),
                
                # Стандалтные шаблоны для сегодня
                (r'погода\s+(сегодня|на\s+сегодня|сейчас|на\s+сегодняшний\s+день)\s+в\s+(.+)$', 1, 2),
                (r'погода\s+в\s+(.+?)\s+(сегодня|на\s+сегодня|сейчас|на\s+сегодняшний\s+день)$', 2, 1),
                
                # Стандалтные шаблоны для завтра
                (r'погода\s+(завтра|завтла|завтрашний день|завтлашний день|на\s+завтра|на\s+завтла)(?:шний день)?\s+в\s+(.+)$', 1, 2),
                (r'погода\s+в\s+(.+?)\s+(завтра|завтла|завтрашний день|завтлашний день|на\s+завтра|на\s+завтла)(?:шний день)?$', 2, 1),
                (r'погода\s+на\s+(завтра|завтла|завтрашний день|завтлашний день|на\s+завтра|на\s+завтла)\s+в\s+(.+)$', 1, 2),
                (r'погода\s+в\s+(.+?)\s+на\s+(завтра|завтла|завтрашний день|завтлашний день|на\s+завтра|на\s+завтла)(?:шний день)?$', 2, 1),
                
                # Шаблоны для недели
                (r'погода\s+на\s+(следующей неделе|неделю)\s+в\s+(.+)$', 1, 2),
                (r'погода\s+в\s+(.+?)\s+на\s+(следующей неделе|неделю)$', 2, 1),
                (r'погода\s+на\s+(неделю)\s+в\s+(.+)$', 1, 2),
                (r'погода\s+в\s+(.+?)\s+на\s+(неделю)$', 2, 1),
                
                # Шаблоны для плогноза погоды с "в голоде" на сегодня
                (r'(?:прогноз|плогноз)\s+погоды\s+в\s+(?:городе|голоде)\s+(.+?)\s+(сегодня|на\s+сегодня|сейчас|на\s+сегодняшний\s+день)$', 2, 1),
                (r'(?:прогноз|плогноз)\s+погоды\s+(сегодня|на\s+сегодня|сейчас|на\s+сегодняшний\s+день)\s+в\s+(?:городе|голоде)\s+(.+)$', 1, 2),
                
                # Шаблоны для плогноза погоды с "в голоде" на завтла
                (r'(?:прогноз|плогноз)\s+погоды\s+в\s+(?:городе|голоде)\s+(.+?)\s+(завтра|завтла|завтрашний день|завтлашний день|на\s+завтра|на\s+завтла)(?:шний день)?$', 2, 1),
                (r'(?:прогноз|плогноз)\s+погоды\s+(завтра|завтла|завтрашний день|завтлашний день|на\s+завтра|на\s+завтла)(?:шний день)?\s+в\s+(?:городе|голоде)\s+(.+)$', 1, 2),
                
                # Шаблоны для плогноза погоды на неделю
                (r'(?:прогноз|плогноз)\s+погоды\s+на\s+(следующей неделе|неделю)\s+в\s+(.+)$', 1, 2),
                (r'(?:прогноз|плогноз)\s+погоды\s+в\s+(.+?)\s+на\s+(следующей неделе|неделю)$', 2, 1),
                
                # Стандартные шаблоны для плогноза погоды на сегодня
                (r'(?:прогноз|плогноз)\s+погоды\s+(сегодня|на\s+сегодня|сейчас|на\s+сегодняшний\s+день)\s+в\s+(.+)$', 1, 2),
                (r'(?:прогноз|плогноз)\s+погоды\s+в\s+(.+?)\s+(сегодня|на\s+сегодня|сейчас|на\s+сегодняшний\s+день)$', 2, 1),
                
                # Стандартные шаблоны для плогноза погоды на завтла
                (r'(?:прогноз|плогноз)\s+погоды\s+(завтра|завтла|завтрашний день|завтлашний день|на\s+завтра|на\s+завтла)(?:шний день)?\s+в\s+(.+)$', 1, 2),
                (r'(?:прогноз|плогноз)\s+погоды\s+в\s+(.+?)\s+(завтра|завтла|завтрашний день|завтлашний день|на\s+завтра|на\s+завтла)(?:шний день)?$', 2, 1),
                (r'(?:прогноз|плогноз)\s+погоды\s+на\s+(завтра|завтла|завтрашний день|завтлашний день|на\s+завтра|на\s+завтла)\s+в\s+(.+)$', 1, 2),
                (r'(?:прогноз|плогноз)\s+погоды\s+в\s+(.+?)\s+на\s+(завтра|завтла|завтрашний день|завтлашний день|на\s+завтра|на\s+завтла)(?:шний день)?$', 2, 1),
                
                # Базовые шаблоны с "в голоде"
                (r'погода\s+в\s+(?:городе|голоде)\s+(.+)$', None, 1),
                (r'(?:прогноз|плогноз)\s+погоды\s+в\s+(?:городе|голоде)\s+(.+)$', None, 1),
                
                # Базовые шаблоны
                (r'погода\s+в\s+(.+)$', None, 1),
                (r'(?:прогноз|плогноз)\s+погоды\s+в\s+(.+)$', None, 1)
            ]

            should_transform = False
            for pattern, period_group, city_group in patterns:
                match = re.search(pattern, query_lower, re.IGNORECASE)
                if match:
                    try:
                        period = match.group(period_group).lower() if period_group else "текущий"
                        city = match.group(city_group).strip()
                        should_transform = any(word in query_lower for word in ["завтла", "плогноз", "голоде"])
                        break
                    except IndexError:
                        continue

            if period and city:
                normalized_city = normalize_city_name(city)
                if not normalized_city:
                    await ctx.send(f"@{current_nick} Не удалось определить город 😕")
                    return

                if period in ['завтра', 'завтла', 'следующий день', 'завтрашний день', 'завтлашний день', 'на завтла', 'на завтра']:
                    forecast_period = 'завтла' if should_transform else 'завтра'
                elif period in ['следующей неделе', 'неделю', 'неделя']:
                    forecast_period = 'неделя'
                elif period in ['сегодня', 'на сегодня', 'сейчас', 'на сегодняшний день', 'текущий']:
                    forecast = await self.get_weather(normalized_city)
                    if forecast:
                        if should_transform:
                            forecast = transform_text_to_l(forecast)
                        await ctx.send(f"@{current_nick} {forecast} 🌤️")
                        return
                else:
                    forecast_period = period

                forecast = await self.get_forecast(normalized_city, forecast_period)
                if forecast:
                    if should_transform:
                        forecast = transform_text_to_l(forecast)
                    await ctx.send(f"@{current_nick} {forecast} 🌤️")
                else:
                    await ctx.send(f"@{current_nick} Прогноз временно недоступен 😟")
                return

            # Пловерка для плостого заплоса погоды
            match = re.search(r'погода\s+в\s+(.+)$', query_lower)
            if match:
                city = match.group(1).strip()
                normalized_city = normalize_city_name(city)
                if weather := await self.get_weather(normalized_city):
                    await ctx.send(f"@{current_nick} {weather[:130]} 🌤️")
                else:
                    await ctx.send(f"@{current_nick} Не удалось получить данные 😕")
                return
            
        time_triggers = ["дата", "число", "день", "время", "влемя", "который час", "котолый час", "времени", "влемени", "числа"]
        if any(t in query_lower for t in time_triggers):
            await ctx.send(f"@{current_nick} {self.get_datetime_info(query_lower)}")
            return

        self.history.append({"ник": current_nick, "текст": user_text})
        if len(self.history) > 10:
            self.history = self.history[-10:]

        try:
            response = await self.chat_stream(current_nick, user_text)
            if response:
                self.dialog_history.append({
                    "user": user_text,
                    "bot": response.replace("л", "р").replace("Л", "Р"),
                    "ник": current_nick
                })
                if len(self.dialog_history) > self.max_history:
                    self.dialog_history = self.dialog_history[-self.max_history:]
                
                if len(response) > 500:
                    response = response[:500]  # Облезаем до 500 символов

                await ctx.send(f"@{current_nick} {response}")
            else:
                await ctx.send(f"@{current_nick} Извините ребята, но я пока не работаю.")
        except Exception as e:
            print(f"Ошибка: {e}")
            await ctx.send(f"@{current_nick} Извините ребята, но я пока не работаю.")


async def main():
    async with DeepSeekBot() as bot:
        await bot.start()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())