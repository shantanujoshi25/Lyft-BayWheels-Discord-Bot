import requests
from typing import Dict, List


class BayWheelsAPI:
    def __init__(self):
        self.base_url = "https://gbfs.lyft.com/gbfs/2.3/bay/en"
        self.station_status_url = f"{self.base_url}/station_status.json"
        self.station_info_url = f"{self.base_url}/station_information.json"
        self.system_info_url = f"{self.base_url}/system_information.json"
        self.vehicle_types_url = f"{self.base_url}/vehicle_types.json"

    def fetch_station_status(self) -> Dict:
        try:
            response = requests.get(self.station_status_url)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"Error fetching station status: {e}")
            return {}

    def fetch_station_information(self) -> Dict:
        try:
            response = requests.get(self.station_info_url)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"Error fetching station information: {e}")
            return {}

    def fetch_vehicle_types(self) -> Dict:
        try:
            response = requests.get(self.vehicle_types_url)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"Error fetching vehicle types: {e}")
            return {}

    def get_station_details_enhanced(self, station_ids: List[str] = None) -> List[Dict]:
        status_data = self.fetch_station_status()
        info_data = self.fetch_station_information()
        vehicle_types_data = self.fetch_vehicle_types()

        if not status_data or not info_data:
            return []

        station_info_lookup = {}
        for station in info_data.get('data', {}).get('stations', []):
            station_info_lookup[station['station_id']] = station

        vehicle_types_lookup = {}
        for vehicle_type in vehicle_types_data.get('data', {}).get('vehicle_types', []):
            vehicle_types_lookup[vehicle_type['vehicle_type_id']] = vehicle_type

        combined_data = []
        for station_status in status_data.get('data', {}).get('stations', []):
            station_id = station_status['station_id']

            if station_ids and station_id not in station_ids:
                continue

            station_info = station_info_lookup.get(station_id, {})

            vehicle_types_available = station_status.get('vehicle_types_available', [])
            ebikes_count = 0
            regular_bikes_count = 0

            for vehicle_type_status in vehicle_types_available:
                vehicle_type_id = vehicle_type_status.get('vehicle_type_id')
                count = vehicle_type_status.get('count', 0)

                vehicle_info = vehicle_types_lookup.get(vehicle_type_id, {})
                propulsion_type = vehicle_info.get('propulsion_type', 'human')

                if propulsion_type == 'electric' or 'electric' in propulsion_type:
                    ebikes_count += count
                else:
                    regular_bikes_count += count

            combined_station = {
                'station_id': station_id,
                'name': station_info.get('name', 'Unknown'),
                'lat': station_info.get('lat'),
                'lon': station_info.get('lon'),
                'capacity': station_info.get('capacity'),
                'total_bikes_available': station_status.get('num_bikes_available', 0),
                'ebikes_available': ebikes_count,
                'regular_bikes_available': regular_bikes_count,
                'docks_available': station_status.get('num_docks_available', 0),
                'bikes_disabled': station_status.get('num_bikes_disabled', 0),
                'docks_disabled': station_status.get('num_docks_disabled', 0),
                'is_installed': station_status.get('is_installed', False),
                'is_renting': station_status.get('is_renting', False),
                'is_returning': station_status.get('is_returning', False),
                'last_reported': station_status.get('last_reported'),
                'vehicle_types_available': vehicle_types_available
            }
            combined_data.append(combined_station)

        return combined_data

    def find_specific_stations(self, station_names: List[str]) -> List[Dict]:
        all_stations = self.get_station_details_enhanced()
        found_stations = []

        for target_name in station_names:
            best_match = None
            best_score = 0

            for station in all_stations:
                station_name = station['name'].lower()
                target_lower = target_name.lower()

                if station_name == target_lower:
                    best_match = station
                    break

                target_words = target_lower.split()
                station_words = station_name.split()

                match_count = sum(
                    1 for word in target_words if any(word in station_word for station_word in station_words))

                if match_count > best_score and match_count > 0:
                    best_score = match_count
                    best_match = station

            if best_match:
                found_stations.append(best_match)
            else:
                print(f"⚠️  No station found matching: {target_name}")

        return found_stations

    def get_station_summary(self, station_names: List[str]) -> None:
        stations = self.find_specific_stations(station_names)

        if not stations:
            print("❌ No stations found matching your criteria")
            return

        print("🚴 BAY WHEELS STATION SUMMARY")
        print("=" * 50)

        for i, station in enumerate(stations, 1):
            print(f"\n📍 Station {i}: {station['name']}")
            print(f"   🆔 ID: {station['station_id']}")
            print(f"   📊 Status: {'🟢 Active' if station['is_renting'] else '🔴 Inactive'}")
            print(f"   ⚡ Electric Bikes: {station['ebikes_available']}")
            print(f"   🚲 Regular Bikes: {station['regular_bikes_available']}")
            print(f"   📦 Total Bikes: {station['total_bikes_available']}")
            print(f"   🅿️  Open Docks: {station['docks_available']}")
            print(f"   🏢 Total Capacity: {station['capacity']}")
            print(f"   📍 Location: {station['lat']:.6f}, {station['lon']:.6f}")

            if station['last_reported']:
                from datetime import datetime
                last_update = datetime.fromtimestamp(station['last_reported'])
                print(f"   🕒 Last Updated: {last_update.strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == "__main__":
    api = BayWheelsAPI()

    target_stations = [
        "San Salvador St at 9th St",
        "4th St at San Carlos St"
    ]

    print("🔍 Searching for your specific stations...")
    print("-" * 40)

    api.get_station_summary(target_stations)

    print("\n🔍 Alternative search with partial names:")
    print("-" * 45)

    alternative_searches = [
        "San Salvador",
        "4th St San Carlos"
    ]

    stations = api.find_specific_stations(alternative_searches)

    if stations:
        print("\n📋 QUICK SUMMARY:")
        for station in stations:
            print(f"• {station['name']}")
            print(f"  ⚡ E-bikes: {station['ebikes_available']} | 🅿️ Docks: {station['docks_available']}")

    print("\n🔧 DEBUG: Stations containing 'San Salvador' or '4th':")
    all_stations = api.get_station_details_enhanced()
    debug_stations = [s for s in all_stations if 'san salvador' in s['name'].lower() or '4th' in s['name'].lower()]

    for station in debug_stations[:10]:
        print(f"  • {station['name']} (ID: {station['station_id']})")