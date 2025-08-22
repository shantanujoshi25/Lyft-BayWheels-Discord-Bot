import requests
from typing import Dict, List


class BayWheelsAPI:
    def __init__(self):
        self.base_url = "https://gbfs.lyft.com/gbfs/2.3/bay/en"
        self.target_stations = {
            "53d1c097-50e3-494d-bddc-bdab49c7c39b": "San Salvador St at 9th St",
            "453a6d0d-31ce-4204-b2e1-2f9532e4b356": "4th St at San Carlos St"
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

    def get_target_stations(self) -> List[Dict]:
        data = self.fetch_data()
        if not data['status'] or not data['info']:
            return []

        status_lookup = {station['station_id']: station for station in data['status']}
        info_lookup = {station['station_id']: station for station in data['info']}
        results = []

        for station_id, station_name in self.target_stations.items():
            status = status_lookup.get(station_id, {})
            info = info_lookup.get(station_id, {})

            if not status:
                continue

            total_bikes = status.get('num_bikes_available', 0)
            ebikes = status.get('num_ebikes_available', 0)
            regular_bikes = total_bikes - ebikes
            open_docks = status.get('num_docks_available', 0)

            station_data = {
                'station_id': station_id,
                'name': station_name,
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
            results.append(station_data)

        return results

    def get_all_stations(self) -> List[Dict]:
        data = self.fetch_data()
        if not data['status'] or not data['info']:
            return []

        status_lookup = {station['station_id']: station for station in data['status']}
        info_lookup = {station['station_id']: station for station in data['info']}
        results = []

        for station_id, status in status_lookup.items():
            info = info_lookup.get(station_id, {})

            total_bikes = status.get('num_bikes_available', 0)
            ebikes = status.get('num_ebikes_available', 0)
            regular_bikes = total_bikes - ebikes
            open_docks = status.get('num_docks_available', 0)

            station_data = {
                'station_id': station_id,
                'name': info.get('name', 'Unknown Station'),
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
            results.append(station_data)

        results.sort(key=lambda x: x['name'])
        return results


def main():
    debug = 0
    api = BayWheelsAPI()
    target_stations = api.get_target_stations()

    if debug == 1:
        all_stations = api.get_all_stations()
        print(f"All Stations Data (Total: {len(all_stations)}):")
        print("-" * 50)
        for station in all_stations:
            print(f"Station: {station['name']}")
            print(f"E-bikes: {station['ebikes']}")
            print(f"Regular bikes: {station['regular_bikes']}")
            print(f"Open docks: {station['open_docks']}")
            print(f"Active: {station['is_active']}")
            print()

    if target_stations:
        san_salvador_station = target_stations[0]
        fourth_st_station = target_stations[1] if len(target_stations) > 1 else None

        print(f"San Salvador - E-bikes: {san_salvador_station['ebikes']}, Regular bikes: {san_salvador_station['regular_bikes']}, Docks: {san_salvador_station['open_docks']}")

        if fourth_st_station:
            print(f"4th St - E-bikes: {fourth_st_station['ebikes']}, Regular bikes: {fourth_st_station['regular_bikes']}, Docks: {fourth_st_station['open_docks']}")
    else:
        print("No data found for target stations")


if __name__ == "__main__":
    main()