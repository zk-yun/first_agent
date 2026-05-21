from openai import OpenAI
from dotenv import load_dotenv
import os
import json
import requests
from datetime import datetime

load_dotenv()

client = OpenAI(
    api_key=os.getenv('DEEPSEEK_API_KEY'),
    base_url = "https://api.deepseek.com"
)
def save_history():
    with open("history.json","w",encoding = "utf-8") as f1:
        json.dump(history_message,f1,ensure_ascii=False,indent=2)

def read_history():
    if os.path.exists("history.json"):
        try:
            with open("history.json","r",encoding = "utf-8") as f2:
                history_message = json.load(f2)
            return history_message
        except Exception as e:
            print(e)
            return []
    else:
        return []

def get_weather(city:str):
    url = "https://api.seniverse.com/v3/weather/now.json"
    api_key = os.getenv('SENIVERSE_API_KEY')
    
    params = {
    "key" : api_key,
    "location" : city,
    "language" : "zh-CN",
    "unit" : "c"
    }
    headers = {
        "user-agent":
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36 Edg/148.0.0.0"}
    response = requests.get(url,params = params,headers = headers)
    if response.status_code == 200:
        response = response.json()
        if city in response["results"][0]["location"]["name"]:
            text = response["results"][0]["now"]["text"]
            temperature = response["results"][0]["now"]["temperature"]
            return f"{city}的天气是{text},温度是{temperature}摄氏度"
        else:
            raise ValueError("城市名称错误")
    else:
        return "获取天气失败"

def forecast_weather(city:str,days: int=1):
    url = "https://api.seniverse.com/v3/weather/daily.json"
    api_key = os.getenv('SENIVERSE_API_KEY')
    params = {
        "key":api_key,
        "location":city,
        "language":"zh-CN",
        "unit":"c",
        "start":0,
        "days":3  
    }
    headers = {
        "user-agent":
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36 Edg/148.0.0.0"}
    response = requests.get(url,params = params,headers = headers)
    if response.status_code == 200:
        response = response.json()
        if city not in response["results"][0]["location"]["name"]:
            raise ValueError("城市名称错误")
        response = response["results"][0]["daily"]
        date = response[days]["date"]
        text_day = response[days]["text_day"]
        text_night = response[days]["text_night"]
        high = response[days]["high"]
        low = response[days]["low"]
        return f"{city}{date}白天的天气是{text_day},晚上上的天气是{text_night},最高温度是{high}摄氏度,最低温度是{low}摄氏度"
    else:
        return "获取天气失败"



def get_current_time():
    time = datetime.now()
    return time.strftime("%Y-%m-%d %H:%M:%S")
    
history_message = []

history_message = read_history()

if history_message == []:
    personality = """
                <Role>
                你是一个可以根据用户输入的问题来决定是否可以查询天气的智能体,你的任务是根据用户的提问判断是否需要去调用已有工具
                </Role>
                <Tools_Info>
                get_weather:专门查当天或者当前时间天气
                get_current_time:专门查当前时间
                forecast_weather:专门查未来三天的天气
                </Tools_Info>
                <Rule>
                现在有三个工具,分别是查询天气和查询时间和查询未来三天天气
                当用户提问今天以及目前天气如何时,调用get_weather函数
                当用户提问未来三天的天气如何时,先调用get_current_time函数获取当地时间,再调用forecast_weather函数
                当用户提问当前时间是几时或者需要用到当时天气时,调用get_current_time函数
                当你不知道用户的问题时,你可以直接回答"我不确定",不要随便给答案,当你发现你调用函数
                错误的时候,你可以自己重新去思考该调用什么函数,不要随便调用其他函数
                </Rule>   
                """
    history_message.append({"role":"system","content":personality})

choice_tool = {"get_weather":get_weather,
               "get_current_time":get_current_time,
               "forecast_weather":forecast_weather}

tools = [
    { 
        "type":"function",
        "function":{
            "name":"get_weather",
            "description":"当user查询某座城市天气时,调用这个函数,当用户输入大于一个城市时,你进行并行操作,直接查多个城市的天气",
            "parameters":{
                "type":"object",
                "properties":{
                    "city":{
                        "type":"string",
                        "description":"用户输入的城市名称"
                    },
                    "days":{
                        "type":"integer",
                        "description":"用户想要查的天数,默认查明天的天气,最高只能查未来三天,即数字最高为3",
                    }
                },"required":["city","days"]
            }
        }
    },
    {
        "type":"function",
        "function":{
            "name":"get_current_time",
            "description":"当用户需要获取或者用到当前时间时,调用该函数",
            "parameters":{
                "type":"object",
                "properties":{

                },"required":[]
            }
        }
    },
    {
        "type":"function",
        "function":{
            "name":"forecast_weather",
            "description":"当用户想查询某座城市未来三天的天气时,调用该函数,如查明天的天气时调用,查后天也能调用,同时查明天和后天也能调用,只要是未来三天都调用该函数",
            "parameters":{
                "type":"object",
                "properties":{
                    "city":{
                        "type":"string",
                        "description":"用户输入的城市名称"
                    },
                    "days":{
                        "type":"integer",
                        "description":"用户想要输入的数字,如明天就是1,后天就是2,大后天就是3最高只能输入3"
                    }
                },"required":["city","days"]
            }
        }
    }
]

def run_agent(question:str):
    history_message.append({"role":"user","content":question})
    for stage in range(5):
        try:     
            response = client.chat.completions.create(
            model = "deepseek-chat",
            messages = history_message,
            stream = False,
            tools = tools,
            tool_choice="auto"
        )
            reply = response.choices[0].message
            history_message.append(reply.model_dump())
            if not reply.tool_calls:
                return reply.content
            for tool_call in reply.tool_calls:
                name = tool_call.function.name
                arg = json.loads(tool_call.function.arguments)
                if name in choice_tool:
                    result = choice_tool[name](**arg)
                    history_message.append({"role":"tool",
                                        "content":result,
                                        "tool_call_id":tool_call.id})
        except ConnectionError:
            history_message.pop()
            print("连接失败，请稍后重试")
        except Exception as e:
            history_message.pop()
            print(f"发生{e}错误")
    return "已经达到最大查询轮"
        
while True:
    question = input("请输入你的问题：")
    if question == "exit":
        break
    elif question == "yes":
        personality = input("请修改该智能体人设:")
        history_message[0]["content"] = personality
        continue
    result = run_agent(question)
    save_history()
    print(result)

