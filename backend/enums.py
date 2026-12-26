from enum import Enum

class Diet(str, Enum):
    VEG = "veg"
    JAIN = "jain"
    EGGETARIAN = "eggetarian"
    NONVEG = "nonveg"

class VegType(str, Enum):
    VEG = "veg"
    EGG = "egg"
    NONVEG = "nonveg"

class Allergen(str, Enum):
    PEANUT = "peanut"
    TREE_NUT = "tree_nut"
    DAIRY = "dairy"
    GLUTEN = "gluten"
    SOY = "soy"
    EGG = "egg"
    SHELLFISH = "shellfish"

class OrderStatus(str, Enum):
    PLACED = "PLACED"
    ACCEPTED = "ACCEPTED"
    PREPARING = "PREPARING"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"

class City(str, Enum):
    DELHI = "Delhi"
    MUMBAI = "Mumbai"
    BENGALURU = "Bengaluru"
    HYDERABAD = "Hyderabad"
    PUNE = "Pune"
    CHENNAI = "Chennai"

class CartOperation(str, Enum):

    ADD = "add"
    SET = "set"
    REMOVE = "remove"
    CLEAR = "clear"