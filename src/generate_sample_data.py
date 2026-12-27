import argparse
import csv
import json
from datetime import date, timedelta
from pathlib import Path
import random

from src.config import load_config


def write_csv(path, rows, delimiter=","):
    fieldnames = list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames, delimiter=delimiter)
        writer.writeheader()
        writer.writerows(rows)
    print(path.name, len(rows))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--env", default="dev", choices=["dev", "prod"])
    args = parser.parse_args()

    config = load_config(args.env)
    load_date = date.fromisoformat(config["load_date"])
    output_dir = (
        Path(config["project_root"])
        / config["incoming_path"]
        / config["load_date"]
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    random.seed(42)
    regions = ["North", "South", "East", "West", "Central"]
    cities = ["Delhi", "Chennai", "Kolkata", "Mumbai", "Indore",
              "Jaipur", "Bengaluru", "Patna", "Pune", "Lucknow"]
    models = ["Magnite", "Kiger", "Triber", "Kwid"]
    fuels = ["Petrol", "Diesel", "CNG"]
    service_types = ["Periodic", "Repair", "Body", "Inspection"]

    dealers = []
    for i in range(1, 11):
        dealers.append({
            "dealer_id": f"DLR{i:03d}",
            "dealer_name": f"Dealer {i}",
            "region": regions[(i - 1) % len(regions)],
            "city": cities[i - 1],
            "status": "ACTIVE",
        })

    vehicles = []
    sales = []
    customer_vehicle_dealer = []

    for i in range(1, 1001):
        vin = f"VIN{i:06d}"
        customer_id = f"CUST{i:06d}"
        dealer_id = f"DLR{((i - 1) % 10) + 1:03d}"
        sale_date = load_date - timedelta(days=random.randint(500, 1200))
        model = random.choice(models)

        vehicles.append({
            "vin": vin,
            "customer_id": customer_id,
            "dealer_id": dealer_id,
            "sale_date": sale_date,
            "model": model,
        })

        sales.append({
            "sale_id": f"SALE{i:06d}",
            "vin": vin,
            "customer_id": customer_id,
            "dealer_id": dealer_id,
            "sale_date": sale_date.isoformat(),
            "model": model,
            "fuel_type": random.choice(fuels),
            "sale_amount": random.randint(600000, 1500000),
        })

        customer_vehicle_dealer.append({
            "customer_id": customer_id,
            "vin": vin,
            "assigned_dealer_id": dealer_id,
            "assignment_date": sale_date.isoformat(),
            "status": "ACTIVE",
        })

    sales.append(dict(sales[0]))
    sales.append(dict(sales[1]))

    bad_sale = dict(sales[2])
    bad_sale["sale_id"] = "SALE_BAD1"
    bad_sale["vin"] = ""
    sales.append(bad_sale)

    bad_sale = dict(sales[3])
    bad_sale["sale_id"] = "SALE_BAD2"
    bad_sale["vin"] = ""
    sales.append(bad_sale)

    service = []
    service_counter = 1

    for index, vehicle in enumerate(vehicles, start=1):
        retained = (index - 1) % 100 < 65
        service_count = 1 if index % 4 == 0 else 2
        if index <= 4:
            service_count += 1

        vehicle_age_days = (load_date - vehicle["sale_date"]).days

        for visit in range(service_count):
            if retained and visit == service_count - 1:
                days_ago = random.randint(10, 330)
            else:
                max_days_ago = min(900, vehicle_age_days - 30)
                days_ago = random.randint(400, max_days_ago)

            service_date = load_date - timedelta(days=days_ago)

            service.append({
                "service_id": f"SVC{service_counter:06d}",
                "vin": vehicle["vin"],
                "customer_id": vehicle["customer_id"],
                "dealer_id": vehicle["dealer_id"],
                "service_date": service_date.isoformat(),
                "service_type": random.choice(service_types),
                "odometer_km": random.randint(5000, 90000),
                "service_amount": random.randint(3000, 25000),
                "status": "COMPLETED",
            })
            service_counter += 1

    for i in range(5):
        service.append(dict(service[i]))

    for i in range(3):
        bad_service = dict(service[10 + i])
        bad_service["service_id"] = f"SVC_BAD{i + 1}"
        bad_service["vin"] = ""
        service.append(bad_service)

    warranty = []
    for i, vehicle in enumerate(vehicles[:600], start=1):
        warranty_end = vehicle["sale_date"] + timedelta(days=1095)
        warranty.append({
            "warranty_id": f"WAR{i:06d}",
            "vin": vehicle["vin"],
            "warranty_start_date": vehicle["sale_date"].isoformat(),
            "warranty_end_date": warranty_end.isoformat(),
            "plan_name": "Standard",
            "status": "ACTIVE" if warranty_end >= load_date else "EXPIRED",
        })

    appointment = []
    for i, vehicle in enumerate(vehicles[:500], start=1):
        appointment_date = load_date + timedelta(days=random.randint(1, 60))
        appointment.append({
            "appointment_id": f"APT{i:06d}",
            "vin": vehicle["vin"],
            "customer_id": vehicle["customer_id"],
            "dealer_id": vehicle["dealer_id"],
            "appointment_date": appointment_date.isoformat(),
            "appointment_type": random.choice(service_types),
            "status": "BOOKED",
        })

    inspection = []
    checklist_items = ["Brake", "Tyre", "Battery", "Engine", "Light", "AC"]
    for i, vehicle in enumerate(vehicles[:300], start=1):
        inspection_date = load_date - timedelta(days=random.randint(1, 90))
        checklist = []
        for item in checklist_items:
            checklist.append({
                "item": item,
                "status": random.choice(["PASS", "PASS", "PASS", "FAIL"]),
            })

        inspection.append({
            "inspection_id": f"INS{i:06d}",
            "vin": vehicle["vin"],
            "dealer_id": vehicle["dealer_id"],
            "inspection_date": inspection_date.isoformat(),
            "odometer_km": random.randint(5000, 90000),
            "checklist": checklist,
        })

    preference = []
    for vehicle in vehicles[:800]:
        preference.append({
            "customer_id": vehicle["customer_id"],
            "email_opt_in": random.choice(["Y", "N"]),
            "sms_opt_in": random.choice(["Y", "N"]),
            "whatsapp_opt_in": random.choice(["Y", "N"]),
            "preferred_channel": random.choice(["EMAIL", "SMS", "WHATSAPP"]),
        })

    write_csv(output_dir / "dealer_profile.csv", dealers)
    write_csv(output_dir / "sales.csv", sales)
    write_csv(output_dir / "customer_vehicle_dealer.csv", customer_vehicle_dealer)
    write_csv(output_dir / "service.tsv", service, delimiter="\t")
    write_csv(output_dir / "warranty_contract.csv", warranty)
    write_csv(output_dir / "appointment.csv", appointment)
    write_csv(output_dir / "communication_preference.csv", preference)

    inspection_path = output_dir / "vehicle_inspection.json"
    with open(inspection_path, "w", encoding="utf-8") as file:
        json.dump(inspection, file, indent=2)
    print(inspection_path.name, len(inspection))


if __name__ == "__main__":
    main()