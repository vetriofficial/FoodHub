from django.core.management.base import BaseCommand
from foodapp.models import Food


class Command(BaseCommand):
    help = "Add sample FoodHub menu items using the food images already in media/food_images."

    def handle(self, *args, **options):
        # These image files are included in the project archive.
        # get_or_create makes this command safe to run more than once.
        foods = [
            {
                "name": "Chicken Dum Biryani",
                "category": "Biryani",
                "description": "Aromatic basmati rice layered with tender chicken, herbs and traditional biryani spices.",
                "price": "189.00",
                "image": "food_images/Homemade_Chicken_Biryani.jpg",
            },
            {
                "name": "Royal Mutton Biryani",
                "category": "Biryani",
                "description": "A rich biryani prepared with slow-cooked mutton, fragrant rice and warming spices.",
                "price": "249.00",
                "image": "food_images/Mutton_Biryani___Best_Food_For_Health.jpg",
            },
            {
                "name": "Beef Bihari Boti Biryani",
                "category": "Biryani",
                "description": "Flavourful rice served with spiced beef pieces and a bold blend of aromatic seasonings.",
                "price": "259.00",
                "image": "food_images/Beef_Bihari_Boti_Biryani_Recipe_by_SooperChef.jpg",
            },
            {
                "name": "Spicy Chicken Noodles",
                "category": "Noodles",
                "description": "Stir-fried noodles tossed with vegetables, chicken, garlic and a spicy house-style sauce.",
                "price": "159.00",
                "image": "food_images/Hot_And_Spicy_Noodles.jpg",
            },
            {
                "name": "Creamy Chicken Pasta",
                "category": "Pasta",
                "description": "Pasta coated in a creamy, herbed sauce and served with seasoned chicken.",
                "price": "179.00",
                "image": "food_images/23_Pasta_and_Chicken_Recipes_Youll_Love_to_Make_for_Dinner.jpg",
            },
            {
                "name": "Bang Bang Fried Rice",
                "category": "Rice",
                "description": "A spicy stir-fried rice dish with vegetables, spring onion and a punchy sauce.",
                "price": "149.00",
                "image": "food_images/Bang_Bang_Fried_Rice.jpg",
            },
            {
                "name": "Classic Chicken Biryani",
                "category": "Biryani",
                "description": "A comforting chicken biryani with basmati rice, mint, onion and balanced spices.",
                "price": "199.00",
                "image": "food_images/Homemade_Chicken_Biryani_N31FQyA.jpg",
            },
            {
                "name": "Chef's Special Chicken Biryani",
                "category": "Biryani",
                "description": "A special chicken biryani with aromatic rice and a generous mix of traditional seasonings.",
                "price": "219.00",
                "image": "food_images/Homemade_Chicken_Biryani_ykUovoL.jpg",
            },
            {
                "name": "Chicken Biryani Family Pack",
                "category": "Biryani",
                "description": "A generous chicken biryani portion with aromatic rice, herbs and a balanced blend of spices.",
                "price": "279.00",
                "image": "food_images/Homemade_Chicken_Biryani_QO8F9oa.jpg",
            },
        ]

        created = 0
        for item in foods:
            _, was_created = Food.objects.get_or_create(
                name=item["name"],
                defaults={
                    "category": item["category"],
                    "description": item["description"],
                    "price": item["price"],
                    "image": item["image"],
                    "available": True,
                },
            )
            created += int(was_created)

        self.stdout.write(self.style.SUCCESS(
            f"FoodHub menu seed complete: {created} new items added; existing matching items were kept."
        ))
