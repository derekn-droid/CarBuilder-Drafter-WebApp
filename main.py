from dataclasses import dataclass
from drafter import *
from bakery import assert_equal
import matplotlib.pyplot as plt

@dataclass
class Car:
    """Car object with stock and modded specs"""
    HP: float = 200
    Weight: float = 3200
    Boost: bool = False
    Drivetrain: str = "FWD"
    EngineSize: float = 2.0
    modifiedEngineSize: float = 2.0
    modifiedHP: float = 200
    modifiedWeight: float = 3200
    modifiedBoost: bool = False
    modifiedTime: float = 0.0
    tireAdjustment: float = 0.0


@dataclass
class State:
    """Store users garage, selected cars, and target time"""
    cars: list[Car]
    selectedCar: int = -1
    comparisonCar: int = -1
    targetTime: float = 5.0


def calculate_0_60(drivetrain: str, weight: float, hp: float, boost: bool) -> float:
    """Estimate the cars 0-60 time using the original formula"""
    ratio = weight / hp
    adjustments = {"RWD": 0.55453,"FWD": 0.65711,"AWD": 0}
    #Regression model for 0-60
    return round(1.19413 + 0.20056 * ratio + 0.00671 * ratio ** 2+ adjustments[drivetrain] - 0.09322 * boost,2)


def modified_time(car: Car) -> float:
    """Calculate the modified 0-60 time"""
    time = calculate_0_60(car.Drivetrain, car.modifiedWeight, car.modifiedHP, car.modifiedBoost)
    return round(max(0.01, time + car.tireAdjustment), 2)


def calculate_modified_hp(car: Car, induction: str, psi: float, engineSize: float,
                          intake: bool, exhaust: bool) -> float:
    """Estimate HP with proportional engine-size scaling and the original upgrade multipliers."""
    hp = car.HP * (engineSize / car.EngineSize)

    if induction == "Naturally Aspirated":
        if car.Boost:
            hp *= 0.60
    elif induction == "Turbocharger":
        hp *= 1 + (psi / 14.7) * 0.75
    elif induction == "Supercharger":
        hp *= 1 + (psi / 14.7) * 0.70

    if intake:
        hp *= 1.02
    if exhaust:
        hp *= 1.03

    return hp


def car_numbers(state: State) -> list[str]:
    """Create car numbers for the dropdown"""
    numbers = []
    for number in range(1, len(state.cars) + 1):
        numbers.append(str(number))

    return numbers


def has_selected_car(state: State) -> bool:
    """Check if the selected car is actually ther"""
    return 0 <= state.selectedCar < len(state.cars)


@route
def index(state: State) -> Page:
    """Main Menu"""
    return Page(state, [
        Header("Car Builder"),
        "Build cars, try modifications, and compare estimated performance.",
        "\nTarget time: " + str(state.targetTime) + " seconds",
        "\n",
        Button("Garage", garage),
        Button("Build Car", build_car),
        Button("Compare Cars", comparison),
        Button("Set Target Time", target_time)
    ])


@route
def garage(state: State) -> Page:
    """List different cars and allow the user to select"""
    content = [Header("Garage")]

    if len(state.cars) == 0:
        content.append("Your garage is empty.")
    else:
        number = 1
        for car in state.cars:
            content.append(
                "Car " + str(number)
                + ": " + str(car.HP) + " HP, "
                + str(car.Weight) + " lbs, "
                + car.Drivetrain
                + " | Modified 0-60: "
                + str(modified_time(car)) + " seconds\n"
            )
            number += 1

        content = content + [
            "Choose a car number:",
            SelectBox("selectedCar", car_numbers(state)),
            Button("Open Car", select_car)
        ]

    content = content + [
        "\n",
        Button("Build Car", build_car),
        Button("Home", index)
    ]

    return Page(state, content)


@route
def select_car(state: State, selectedCar: int) -> Page:
    """Make the user selected car the current car being looked at"""
    if selectedCar < 1 or selectedCar > len(state.cars):
        return garage(state)

    # Car numbers start at 1 but lists start at 0
    state.selectedCar = selectedCar - 1
    return stock_car(state)


@route
def build_car(state: State) -> Page:
    """Add a default car and make it the selected car"""
    state.cars.append(Car())
    state.selectedCar = len(state.cars) - 1
    return stock_car(state)


@route
def stock_car(state: State) -> Page:
    """User enters stock car specs and saves"""
    if not has_selected_car(state):
        return garage(state)

    car = state.cars[state.selectedCar]

    return Page(state, [
        Header("Stock Car Specs"),

        "Horsepower:",
        TextBox("HP", car.HP, "number"), "\n",

        "Weight (lbs):",
        TextBox("Weight", car.Weight, "number"), "\n",

        "Forced Induction:",
        SelectBox("Boost", ["True", "False"], str(car.Boost)), "\n",

        "Engine Size (L):",
        TextBox("EngineSize", car.EngineSize, "number"), "\n",

        "Drivetrain:",
        SelectBox(
            "Drivetrain",
            ["AWD", "FWD", "RWD"],
            car.Drivetrain
        ),

        "\nSaving stock specs resets this car's modifications.",
        "\n",
        Button("Calculate Performance", calculatePerformance),
        Button("Garage", garage)
    ])


@route
def calculatePerformance(state: State, HP: float, Weight: float, Boost: str,
                         EngineSize: float, Drivetrain: str) -> Page:
    """Save valid stock specifications and calculate the performance"""
    if not has_selected_car(state):
        return garage(state)
    if HP <= 0 or Weight <= 0 or EngineSize <= 0:
        return Page(state, [
            Header("Check Your Input"),
            "Enter positive values.",
            Button("Back", stock_car)
        ])
    
    car = state.cars[state.selectedCar]

    car.HP = HP
    car.Weight = Weight
    car.Boost = Boost == "True"
    car.EngineSize = EngineSize
    car.modifiedEngineSize = EngineSize
    car.Drivetrain = Drivetrain

    car.modifiedHP = HP
    car.modifiedWeight = Weight
    car.modifiedBoost = car.Boost
    car.tireAdjustment = 0.0
    car.modifiedTime = modified_time(car)

    return Page(state, [
        Header("Stock Performance"),
        "Estimated 0-60: " + str(car.modifiedTime) + " seconds",
        "\n",
        Button("Modify Car", modify_car),
        Button("Compare Cars", comparison),
        Button("Garage", garage)
    ])


@route
def modify_car(state: State) -> Page:
    """Display inputs for the selected car's mods"""
    if not has_selected_car(state):
        return garage(state)

    car = state.cars[state.selectedCar]
    tires = "All Season"
    induction_type = "Naturally Aspirated"

    if car.Boost:
        induction_type = "Turbocharger"
    if car.tireAdjustment > 0:
        tires = "Winter"
    elif car.tireAdjustment < 0:
        tires = "Summer"

    preview = calculate_modified_hp(car, induction_type, 5, car.modifiedEngineSize, False, False)

    return Page(state, [
        Header("Modify Car"),

        "Choose modifications to calculate horsepower from your stock specifications.",
        "\nInduction Type:",
        SelectBox("induction", ["Naturally Aspirated", "Turbocharger", "Supercharger"],
                  induction_type, on_change="preview_hp"), "\n",

        "Additional Boost (PSI):",
        TextBox("psi", 5, "number", step="any", on_input="preview_hp"), "\n",

        "Engine Size After Modification (L):",
        TextBox("engineSize", car.modifiedEngineSize, "number", step="any", on_input="preview_hp"), "\n",

        "Weight Reduction (lbs):",
        TextBox("reduction", 0, "number"), "\n",

        "Tires:",
        SelectBox("tires", ["All Season", "Winter", "Summer"], tires), "\n",

        "Performance Intake:",
        CheckBox("intake", on_change="preview_hp"), "\n",

        "Performance Exhaust:",
        CheckBox("exhaust", on_change="preview_hp"), "\n",

        Button("Calculate Modified Performance", calculateModified),
        Button("Garage", garage), "\n",
        Header("Estimated Horsepower"),
        Output("hp_preview", ["Estimated HP: " + str(round(preview, 1))])
    ])


@route
def preview_hp(state: State, induction: str, psi: str, engineSize: str,
               intake: bool, exhaust: bool) -> Fragment:
    """Update the horsepower preview when a mod input changes."""
    if not has_selected_car(state):
        return Fragment(state, ["Choose a car first."], target="#hp_preview")

    if psi == "":
        psi = "0"
    if engineSize == "":
        return Fragment(state, ["Enter a positive engine size."], target="#hp_preview")

    pressure = float(psi)
    engine_size = float(engineSize)
    if pressure < 0 or engine_size <= 0:
        return Fragment(state, ["Invalid modification values."], target="#hp_preview")

    car = state.cars[state.selectedCar]
    hp = calculate_modified_hp(car, induction, pressure, engine_size, intake, exhaust)
    return Fragment(state, ["Estimated HP: " + str(round(hp, 1))], target="#hp_preview")


@route
def recommended_modifications(state: State, goal: float) -> Fragment:
    """Estimate the additional horsepower needed to reach a target 0-60 time."""
    if not has_selected_car(state):
        return Fragment(state, ["Choose a car first."], target="#goal_results")

    car = state.cars[state.selectedCar]
    if goal <= 0:
        result = "Enter a positive target time."
    elif goal >= modified_time(car):
        result = "Your car already meets this goal!"
    else:
        hp = car.modifiedHP
        time = modified_time(car)
        while hp < 10000 and time > goal:
            hp += 5
            time = calculate_0_60(car.Drivetrain, car.modifiedWeight, hp, car.modifiedBoost)
            time = round(time + car.tireAdjustment, 2)

        if time > goal:
            result = "Goal is out of range"
        else:
            gain = round(hp - car.modifiedHP, 1)
            result = "Estimated horsepower needed: " + str(round(hp, 1)) + " HP. "
            result += "Additional horsepower: " + str(gain) + " HP."

    return Fragment(state, [result], target="#goal_results")


@route
def calculateModified(state: State, induction: str, psi: float, reduction: float, tires: str,
                      intake: bool, exhaust: bool, engineSize: float) -> Page:
    """Save mod and if the car meets the goal"""
    if not has_selected_car(state):
        return garage(state)

    car = state.cars[state.selectedCar]

    if psi < 0 or reduction < 0 or reduction >= car.Weight or engineSize <= 0:
        return Page(state, [
            Header("Check Your Input"),
            "Invalid modification values.",
            Button("Back", modify_car)
        ])

    car.modifiedHP = calculate_modified_hp(car, induction, psi, engineSize, intake, exhaust)
    car.modifiedWeight = car.Weight - reduction
    car.modifiedEngineSize = engineSize
    car.modifiedBoost = False
    if induction in ["Turbocharger", "Supercharger"]:
        car.modifiedBoost = car.Boost or psi > 0
    
    tire_coefficients = {"All Season": 0, "Winter": 0.25, "Summer": -0.15}
    car.tireAdjustment = tire_coefficients[tires]

    car.modifiedTime = modified_time(car)

    if car.modifiedTime <= state.targetTime:
        message = "Your car meets your target time!"
    else:
        message = "Your car has not reached your target time yet."

    stock_time = calculate_0_60(
        car.Drivetrain,
        car.Weight,
        car.HP,
        car.Boost
    )
    
    plt.figure()
    plt.plot([0, stock_time], [0, 60], label="Stock")
    plt.plot([0, car.modifiedTime], [0, 60], label="Modified")
    plt.xlabel("Time (seconds)")
    plt.ylabel("Speed (mph)")
    plt.title("0-60 Acceleration Comparison")
    plt.grid(True)
    plt.legend()

    return Page(state, [
        Header("Modified Performance"),
        "Stock 0-60: " + str(stock_time) + " seconds",
        "\nModified 0-60: " + str(car.modifiedTime) + " seconds",
        "\nTarget: " + str(state.targetTime) + " seconds",
        "\n" + message,
        "\nStock HP: " + str(car.HP),
        "\nModified HP: " + str(round(car.modifiedHP, 1)),
        "\nStock Weight: " + str(car.Weight) + " lbs",
        "\nModified Weight: " + str(car.modifiedWeight) + " lbs",
        "\nTime Saved: " + str(round(stock_time - car.modifiedTime, 2)) + " seconds",
        "\n",
        Button("Modify Again", modify_car),
        Button("Compare Cars", comparison),
        Button("Garage", garage),
        MatPlotLibPlot(),
        Header("Target 0-60 Calculator"),
        "Desired 0-60 time:",
        TextBox("goal", state.targetTime, "number", step="any"),
        Button("Find Goal", recommended_modifications),
        Output("goal_results", ["Enter your target time."])
    ])


@route
def comparison(state: State) -> Page:
    """Allow the user to choose two cars to compare"""
    if len(state.cars) < 2:
        return Page(state, [
            Header("Compare Cars"),
            "Build at least two cars before comparing.",
            Button("Build Car", build_car),
            Button("Home", index)
        ])

    numbers = car_numbers(state)

    return Page(state, [
        Header("Compare Cars"),
        "Choose car numbers from your garage.",
        "\nFirst Car:",
        SelectBox("selectedCar", numbers, "1"),
        "\nSecond Car:",
        SelectBox("comparisonCar", numbers, "2"),
        "\n",
        Button("Compare", compare_cars),
        Button("Garage", garage)
    ])


@route
def compare_cars(state: State, selectedCar: int, comparisonCar: int) -> Page:
    """Save two selected cars and compare the performance"""
    if (selectedCar < 1 or selectedCar > len(state.cars)
            or comparisonCar < 1 or comparisonCar > len(state.cars)):
        return comparison(state)

    if selectedCar == comparisonCar:
        return Page(state, [
            Header("Check Your Input"),
            "Choose two different cars.",
            Button("Back", comparison)
        ])

    state.selectedCar = selectedCar - 1
    state.comparisonCar = comparisonCar - 1

    first = state.cars[state.selectedCar]
    second = state.cars[state.comparisonCar]

    first_time = modified_time(first)
    second_time = modified_time(second)

    if first_time < second_time:
        message = "Car " + str(selectedCar) + " is quicker."
    elif second_time < first_time:
        message = "Car " + str(comparisonCar) + " is quicker."
    else:
        message = "Both cars have the same estimated time."
    plt.figure()
    plt.bar(["Car " + str(selectedCar), "Car " + str(comparisonCar)], [first_time, second_time])
    plt.ylabel("Estimated 0-60 Time (seconds)")
    plt.title("Car Comparison")
    return Page(state, [
        Header("Comparison Results"),
        "Car " + str(selectedCar) + ": "
        + str(first_time) + " seconds",
        "\nCar " + str(comparisonCar) + ": "
        + str(second_time) + " seconds",
        "\n" + message,
        "\n",
        Button("Compare Again", comparison),
        Button("Garage", garage),
        MatPlotLibPlot()
    ])


@route
def target_time(state: State) -> Page:
    """Allow user to select a target 0-60 time"""
    return Page(state, [
        Header("Target Time"),
        "Current target: " + str(state.targetTime) + " seconds",
        "\nNew target 0-60 time:",
        TextBox("targetTime", state.targetTime, "number"),
        "\n",
        Button("Save Target", save_target),
        Button("Home", index)
    ])


@route
def save_target(state: State, targetTime: float) -> Page:
    """Save the users target time"""
    if targetTime <= 0:
        return Page(state, [
            Header("Check Your Input"),
            "Enter a positive target time.",
            Button("Back", target_time)
        ])

    state.targetTime = targetTime
    return target_time(state)


def run_tests() -> int:
    """Test all the calculations and functions"""

    #Test the 0-60 calc
    assert_equal(calculate_0_60("FWD", 3200, 200, False),6.78)
    assert_equal(calculate_0_60("AWD", 3000, 300, True),3.78)

    #Test the index funciton
    page = index(State([]))
    assert_equal(page.content[0], Header("Car Builder"))

    #Test garage with no vehicle
    page = garage(State([]))
    assert_equal(page.content[1], "Your garage is empty.")

    #Test garage with vehicle
    page = garage(State([Car()]))
    assert_equal(page.content[1],"Car 1: 200 HP, 3200 lbs, FWD"+ " | Modified 0-60: 6.78 seconds\n")

    # Test building the car
    state = State([])
    build_car(state)
    assert_equal(state.cars, [Car()])
    assert_equal(state.selectedCar, 0)

    # Test choosing car
    state = State([Car(), Car()])
    select_car(state, 2)
    assert_equal(state.selectedCar, 1)

    #Test the spec page
    page = stock_car(State([Car()], 0))
    assert_equal(page.content[0], Header("Stock Car Specs"))

    #Test saving stock specs
    state = State([Car()], 0)
    calculatePerformance(state, 300, 3000, "True", 3.0, "AWD")
    assert_equal(state.cars[0].HP, 300)
    assert_equal(state.cars[0].Weight, 3000)
    assert_equal(state.cars[0].Boost, True)
    assert_equal(state.cars[0].Drivetrain, "AWD")
    assert_equal(state.cars[0].EngineSize, 3.0)
    assert_equal(state.cars[0].modifiedTime, 3.78)

    #Invalid stock input should leave the starting specs normal.
    page = calculatePerformance(state, 0, 3200, "False", 2.0, "FWD")
    assert_equal(page.content[1], "Enter positive values.")
    assert_equal(state.cars[0].HP, 300)

    #Test the mods page.
    page = modify_car(State([Car()], 0))
    assert_equal(page.content[0], Header("Modify Car"))

    #Test saving mods
    state = State([Car()], 0)
    calculateModified(state, "Turbocharger", 9.8, 200, "Summer", False, False, 2.0)
    assert_equal(state.cars[0].modifiedHP, 300.0)
    assert_equal(state.cars[0].modifiedWeight, 3000)
    assert_equal(state.cars[0].modifiedBoost, True)
    assert_equal(state.cars[0].tireAdjustment, -0.15)

    #Modifying the car doesnt change stored stock specs
    assert_equal(state.cars[0].HP, 200)
    assert_equal(state.cars[0].Weight, 3200)

    #If mod fails make sure previous build is kept
    page = calculateModified(state, "Turbocharger", -10, 200, "All Season", False, False, 2.0)
    assert_equal(page.content[1], "Invalid modification values.")
    assert_equal(state.cars[0].modifiedHP, 300.0)

    #Test what happens if you compare with not enough cars
    page = comparison(State([]))
    assert_equal(page.content[1], "Build at least two cars before comparing.")

    #Test the comparison page
    page = comparison(State([Car(), Car()]))
    assert_equal(page.content[0], Header("Compare Cars"))

    #Test which car is quicker
    state = State([
        Car(),
        Car(Drivetrain="AWD", modifiedHP=300, modifiedWeight=3000)
    ])
    page = compare_cars(state, 1, 2)
    assert_equal(state.selectedCar, 0)
    assert_equal(state.comparisonCar, 1)
    assert_equal(page.content[3], "\nCar 2 is quicker.")

    #if you compare the same car
    page = compare_cars(state, 1, 1)
    assert_equal(page.content[1], "Choose two different cars.")

    #If both cars are are equal in 0-60 time
    page = compare_cars(State([Car(), Car()]), 1, 2)
    assert_equal(page.content[3], "\nBoth cars have the same estimated time.")

    #Test header in target time
    page = target_time(State([]))
    assert_equal(page.content[0], Header("Target Time"))

    #Saving
    state = State([])
    save_target(state, 4.5)
    assert_equal(state.targetTime, 4.5)

    #Invalid target should return previous
    page = save_target(state, -1)
    assert_equal(page.content[1], "Enter a positive target time.")
    assert_equal(state.targetTime, 4.5)
    
    #Verify the hp estimate display
    state = State([Car()], 0)
    result = preview_hp(state, "Turbocharger", "9.8", "2.0", False, False)
    assert_equal(result.content, ["Estimated HP: 300.0"])

    #if car already meets acceleration goal
    result = recommended_modifications(state, 7.0)
    assert_equal(result.content, ["Your car already meets this goal!"])
    
    return 0


set_site_information(
    author="Derek Nelson",
    description="Build, modify, and compare estimated 0-60 times of cars",
    sources=[
        "Personal Code",
        "AI assisted regression model for 0-60 estimates using",
        "Data for model "
        "https://github.com/geoffmyers/car-performance-comparison/blob/main/public/data/car-performance-data.csv",
        "Drafter documentation: https://drafter-edu.github.io/drafter/",
    ],
    planning="Garage, stock specifications, modifications, comparisons, and goals.",
    links=[]
)

run_tests()
start_server(State([]))
