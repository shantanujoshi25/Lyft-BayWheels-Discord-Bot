import discord
from discord.ext import commands, tasks
from discord import ui
import requests
from typing import Dict, List
from datetime import datetime, time
import os


class BayWheelsAPI:
    def __init__(self):
        self.base_url = "https://gbfs.lyft.com/gbfs/2.3/bay/en"
        self.all_stations = {
            "53d1c097-50e3-494d-bddc-bdab49c7c39b": {
                "nickname": "Near Housing Building",
                "street": "San Salvador St at 9th St",
                "emoji": "🏠"
            },
            "453a6d0d-31ce-4204-b2e1-2f9532e4b356": {
                "nickname": "Near LaVictoria",
                "street": "4th St at San Carlos St",
                "emoji": "🌮"
            },
            "753e3e72-9498-4eef-a006-be1848cb36b3": {
                "nickname": "Super Taqueria",
                "street": "William St at 10th St",
                "emoji": "🌮"
            },
            "bd217291-f4ad-4e1d-8c13-e27d39a35fef": {
                "nickname": "Housing 7-11",
                "street": "5th St at San Salvador St",
                "emoji": "🏪"
            },
            "c52ca98a-70c6-42da-9867-4f35060b5d2e": {
                "nickname": "Library",
                "street": "San Fernando St at 4th St",
                "emoji": "📚"
            },
            "ed707a89-a68d-4921-a4cb-16c268e45a5b": {
                "nickname": "Engineering Building",
                "street": "San Fernando St at 7th St",
                "emoji": "🔧"
            },
            "7ae6ad74-9212-4a2b-bb52-aba03cb533e2": {
                "nickname": "Grocery Outlet",
                "street": "Santa Clara St at 7th St",
                "emoji": "🛒"
            }
        }
        self.target_stations = {
            "53d1c097-50e3-494d-bddc-bdab49c7c39b": "Near Housing Building",
            "453a6d0d-31ce-4204-b2e1-2f9532e4b356": "Near LaVictoria"
        }

    def fetch_data(self) -> Dict:
        try:
            status_response = requests.get(f"{self.base_url}/station_status.json", timeout=10)
            status_response.raise_for_status()
            status_data = status_response.json()

            info_response = requests.get(f"{self.base_url}/station_information.json", timeout=10)
            info_response.raise_for_status()
            info_data = info_response.json()

            return {
                'status': status_data.get('data', {}).get('stations', []),
                'info': info_data.get('data', {}).get('stations', [])
            }
        except requests.RequestException as e:
            print(f"Error fetching data: {e}")
            return {'status': [], 'info': []}

    def get_station_data(self, station_id: str) -> Dict:
        data = self.fetch_data()
        if not data['status'] or not data['info']:
            return {}

        status_lookup = {station['station_id']: station for station in data['status']}
        info_lookup = {station['station_id']: station for station in data['info']}

        status = status_lookup.get(station_id, {})
        info = info_lookup.get(station_id, {})

        if not status:
            return {}

        total_bikes = status.get('num_bikes_available', 0)
        ebikes = status.get('num_ebikes_available', 0)
        regular_bikes = total_bikes - ebikes
        open_docks = status.get('num_docks_available', 0)
        station_info = self.all_stations.get(station_id, {})

        return {
            'station_id': station_id,
            'name': station_info.get('nickname', 'Unknown Station'),
            'street': station_info.get('street', ''),
            'emoji': station_info.get('emoji', '📍'),
            'ebikes': ebikes,
            'regular_bikes': regular_bikes,
            'total_bikes': total_bikes,
            'open_docks': open_docks,
            'capacity': info.get('capacity', 0),
            'is_active': status.get('is_renting', 0) == 1,
            'latitude': info.get('lat'),
            'longitude': info.get('lon'),
            'last_updated': status.get('last_reported')
        }

    def get_target_stations(self) -> List[Dict]:
        results = []
        for station_id in self.target_stations.keys():
            station_data = self.get_station_data(station_id)
            if station_data:
                results.append(station_data)
        return results



class StationSelect(ui.Select):
    def __init__(self, api: BayWheelsAPI):
        self.api = api

        # Create options for dropdown
        options = []
        for station_id, station_info in api.all_stations.items():
            options.append(discord.SelectOption(
                label=station_info['nickname'],
                description=station_info['street'],
                emoji=station_info['emoji'],
                value=station_id
            ))

        super().__init__(
            placeholder="🚴 Choose a station to check...",
            min_values=1,
            max_values=1,
            options=options
        )

    async def callback(self, interaction: discord.Interaction):
        selected_station_id = self.values[0]

        await interaction.response.defer()

        try:
            station_data = self.api.get_station_data(selected_station_id)

            if not station_data:
                await interaction.followup.send("❌ Unable to fetch data for that station right now.")
                return

            embed = create_single_station_embed(station_data)
            await interaction.followup.send(embed=embed)

        except Exception as e:
            print(f"Error in dropdown callback: {e}")
            await interaction.followup.send("❌ Something went wrong. Please try again!")


class StationView(ui.View):
    def __init__(self, api: BayWheelsAPI):
        super().__init__(timeout=300)  # 5 minute timeout
        self.add_item(StationSelect(api))


intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)
bay_wheels_api = BayWheelsAPI()

SCHEDULED_TIMES = [
    time(7, 45),
    time(12, 55),
    time(13, 50),
    time(16, 55),
]
sent_today = set()
SCHEDULE_CHANNEL_ID = None


@bot.event
async def on_ready():
    print(f'{bot.user} has connected to Discord!')
    print(f'Bot is in {len(bot.guilds)} servers')
    print(f'Monitoring {len(bay_wheels_api.all_stations)} stations total')
    scheduled_updates.start()
    print("Scheduled updates started!")
    print(f"Will send updates at: {[t.strftime('%I:%M %p') for t in SCHEDULED_TIMES]} (weekdays only)")


@bot.event
async def on_message(message):
    if message.author == bot.user:
        return

    message_content = message.content.lower().strip()

    if 'bike' in message_content or message_content == '.':
        print(f"Triggered by {message.author}: '{message.content}'")
        await handle_main_stations_request(message)

    await bot.process_commands(message)


@tasks.loop(minutes=1)
async def scheduled_updates():
    now = datetime.now()
    current_time_str = now.strftime('%H:%M')

    if now.weekday() >= 5:
        if current_time_str == '00:00':
            sent_today.clear()
            print("Reset daily schedule tracker (weekend)")
        return

    for scheduled_time in SCHEDULED_TIMES:
        scheduled_str = scheduled_time.strftime('%H:%M')

        if current_time_str == scheduled_str and scheduled_str not in sent_today:
            day_name = now.strftime('%A')
            print(f"Sending scheduled update at {scheduled_str} ({day_name})")
            sent_today.add(scheduled_str)
            await send_scheduled_update()
            break

    if current_time_str == '00:00':
        sent_today.clear()
        print("Reset daily schedule tracker")


async def send_scheduled_update():
    try:
        stations = bay_wheels_api.get_target_stations()

        if not stations:
            print("No station data available for scheduled update")
            return

        embed = create_bike_embed(stations, is_scheduled=True)

        if SCHEDULE_CHANNEL_ID:
            channel = bot.get_channel(SCHEDULE_CHANNEL_ID)
            if channel:
                await channel.send(embed=embed)
                print(f"Sent scheduled update to #{channel.name}")
            else:
                print(f"Channel with ID {SCHEDULE_CHANNEL_ID} not found")
        else:
            for guild in bot.guilds:
                for channel in guild.text_channels:
                    if channel.permissions_for(guild.me).send_messages:
                        try:
                            await channel.send(embed=embed)
                            print(f"Sent scheduled update to #{channel.name} in {guild.name}")
                            break
                        except discord.Forbidden:
                            continue
    except Exception as e:
        print(f"Error sending scheduled update: {e}")


def create_bike_embed(stations: List[Dict], is_scheduled: bool = False) -> discord.Embed:
    title = "🚴 Bay Wheels Status"
    if is_scheduled:
        title += " (Scheduled Update)"

    embed = discord.Embed(
        title=title,
        color=0x00D4AA,
        timestamp=datetime.now()
    )

    description = ""

    for i, station in enumerate(stations):
        status_emoji = "🟢" if station['is_active'] else "🔴"

        if i > 0:
            description += "\n\n"

        description += f"**{status_emoji} {station['name']}**\n"
        description += f"⚡ E-bikes: `{station['ebikes']}`\n"
        description += f"🚲 Regular bikes: `{station['regular_bikes']}`\n"
        description += f"🅿️ Open docks: `{station['open_docks']}`"

    embed.description = description
    embed.set_footer(text="🔄 Live data from Bay Wheels")

    return embed


def create_single_station_embed(station: Dict) -> discord.Embed:
    status_emoji = "🟢" if station['is_active'] else "🔴"

    embed = discord.Embed(
        title=f"{station['emoji']} {station['name']}",
        color=0x00D4AA,
        timestamp=datetime.now()
    )

    description = f"**{status_emoji} {station['street']}**\n\n"
    description += f"⚡ E-bikes: `{station['ebikes']}`\n"
    description += f"🚲 Regular bikes: `{station['regular_bikes']}`\n"
    description += f"🅿️ Open docks: `{station['open_docks']}`\n"
    description += f"🏢 Total capacity: `{station['capacity']}`"

    embed.description = description
    embed.set_footer(text="🔄 Live data from Bay Wheels")

    return embed


async def handle_main_stations_request(message):
    try:
        async with message.channel.typing():
            stations = bay_wheels_api.get_target_stations()

            if not stations:
                await message.reply("❌ Unable to fetch station data right now. Try again in a moment!")
                return

            embed = create_bike_embed(stations)
            await message.reply(embed=embed)
    except Exception as e:
        print(f"Error handling main stations request: {e}")
        await message.reply("❌ Something went wrong. Please try again!")


@bot.command(name='bikes')
async def bikes_command(ctx):
    await handle_main_stations_request(ctx.message)


@bot.command(name='check')
async def check_command(ctx):
    view = StationView(bay_wheels_api)
    embed = discord.Embed(
        title="🚴 Station Selector",
        description="Choose a station from the dropdown below to check its current status:",
        color=0x3498DB
    )
    await ctx.reply(embed=embed, view=view)


@bot.command(name='spots')
async def spots_command(ctx):
    view = StationView(bay_wheels_api)
    embed = discord.Embed(
        title="📍 All Monitored Locations",
        description="Select any location to see current bike availability:",
        color=0x3498DB
    )
    await ctx.reply(embed=embed, view=view)


@bot.command(name='locations')
async def locations_command(ctx):
    embed = discord.Embed(
        title="📍 All Monitored Locations",
        color=0x9B59B6
    )

    description = "**Available locations:**\n\n"
    for station_id, station_info in bay_wheels_api.all_stations.items():
        description += f"{station_info['emoji']} **{station_info['nickname']}**\n"
        description += f"   {station_info['street']}\n\n"

    description += "*Use `!check` or `!spots` to select a station*"
    embed.description = description

    await ctx.reply(embed=embed)


@bot.command(name='schedule')
async def schedule_command(ctx):
    now = datetime.now()
    day_name = now.strftime('%A')

    schedule_text = "📅 **Scheduled Updates (Weekdays Only):**\n"
    for t in SCHEDULED_TIMES:
        schedule_text += f"• {t.strftime('%I:%M %p')}\n"

    schedule_text += f"\n**Today:** {day_name}"

    if now.weekday() >= 5:
        schedule_text += " (No scheduled updates on weekends)"
        schedule_text += f"\n**Next update:** Monday at {SCHEDULED_TIMES[0].strftime('%I:%M %p')}"
    else:
        schedule_text += f"\n**Next update:** {get_next_update_time()}"

    schedule_text += "\n\n*Scheduled updates show main 2 stations only*"

    await ctx.reply(schedule_text)


@bot.command(name='setchannel')
async def set_channel_command(ctx):
    global SCHEDULE_CHANNEL_ID
    SCHEDULE_CHANNEL_ID = ctx.channel.id
    await ctx.reply(f"✅ Scheduled updates will be sent to #{ctx.channel.name} (weekdays only)")


def get_next_update_time() -> str:
    now = datetime.now()
    current_time = now.time()

    if now.weekday() >= 5:
        return f"Monday at {SCHEDULED_TIMES[0].strftime('%I:%M %p')}"

    for scheduled_time in SCHEDULED_TIMES:
        if current_time < scheduled_time:
            return scheduled_time.strftime('%I:%M %p')

    if now.weekday() == 4:
        return f"Monday at {SCHEDULED_TIMES[0].strftime('%I:%M %p')}"
    else:
        return f"Tomorrow at {SCHEDULED_TIMES[0].strftime('%I:%M %p')}")


@bot.command(name='ping')
async def ping_command(ctx):
    latency = round(bot.latency * 1000)
    await ctx.reply(f"🏓 Pong! {latency}ms")


def main():
    BOT_TOKEN = os.getenv('DISCORD_BOT_TOKEN', 'fallback_token_here')

    if not BOT_TOKEN:
        print("Please set DISCORD_BOT_TOKEN environment variable!")
        return

    try:
        bot.run(BOT_TOKEN)
    except discord.LoginFailure:
        print("Invalid bot token!")
    except Exception as e:
        print(f"Error starting bot: {e}")


if __name__ == "__main__":
    main()