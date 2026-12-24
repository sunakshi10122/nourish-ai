"""Builds nourish/data/recipes.json from the compact table below.

Edit this table to add recipes, then run:  python scripts/build_recipes.py

Columns: id | name | slots | diet | cuisine | mins | kcal | P | C | F | fibre |
         Rs/serving | ingredients(name,qty,unit;...) | allergens | tags |
         protein_source | steps(|-separated)
Macros are per ONE serving and are approximate (IFCT-style standard values).
"""
import json
import pathlib

T = [
# ---------------- BREAKFAST ----------------
("besan_chilla_paneer","Besan Chilla with Paneer-Veg Stuffing","breakfast","veg","North Indian",20,380,22,34,17,7,32,"besan,60,g;paneer,50,g;onion,30,g;tomato,30,g;oil,5,ml;green chilli,1,pcs","dairy","high_protein,quick","paneer","Whisk besan with water, salt and ajwain into a batter.|Cook thin chillas on a non-stick tawa.|Fill with crumbled paneer, onion and tomato; fold and serve."),
("soya_paratha","Soya Granule Paratha with Curd","breakfast","veg","North Indian",25,420,24,52,12,9,22,"whole wheat flour,70,g;soya granules,25,g;onion,30,g;curd,80,g;oil,5,ml","gluten,dairy,soy","high_protein,budget","soy","Soak soya granules 10 min, squeeze and spice with onion.|Stuff into wheat dough and roll parathas.|Roast with a little oil; serve with curd."),
("moong_chilla","Moong Dal Chilla with Mint Chutney","breakfast","veg","North Indian",20,300,18,40,6,8,15,"moong dal,60,g;onion,30,g;coriander,10,g;mint,10,g;oil,5,ml","","budget,high_protein","dal","Soak and grind moong dal to a batter.|Add onion, coriander and spices.|Cook chillas; serve with mint chutney."),
("masala_oats","Masala Oats with Peanuts","breakfast","veg","Modern Indian",15,330,13,50,8,8,14,"rolled oats,50,g;peanuts,15,g;mixed veg,60,g;oil,5,ml","peanut","quick,budget","oats","Temper cumin, onion and veg in oil.|Add oats, water and spices; cook 5 min.|Top with roasted peanuts."),
("peanut_poha","Peanut Poha with Sprouts","breakfast","veg","Maharashtrian",15,350,12,55,9,6,14,"poha,60,g;peanuts,15,g;sprouted moong,30,g;onion,30,g;oil,5,ml","peanut","quick,budget","peanut","Rinse poha and drain.|Temper mustard, curry leaves, peanuts, onion; add sprouts.|Toss in poha, turmeric and lemon; steam 2 min."),
("ragi_dosa","Ragi Dosa with Peanut Chutney","breakfast","veg","South Indian",25,340,11,56,8,7,16,"ragi flour,50,g;rice flour,20,g;peanuts,15,g;curd,50,g;oil,5,ml","peanut,dairy","millet","millet","Mix ragi, rice flour, curd and water into a thin batter.|Pour and cook crisp dosas.|Serve with ground peanut chutney."),
("egg_bhurji_toast","Egg Bhurji on Multigrain Toast","breakfast","egg","Indian",15,360,24,28,17,5,28,"eggs,3,pcs;multigrain bread,2,pcs;onion,30,g;tomato,30,g;oil,5,ml","egg,gluten","high_protein,quick","egg","Saute onion, tomato and spices.|Scramble in the eggs until just set.|Serve on toasted multigrain bread."),
("omelette_wrap","Masala Omelette Roti Wrap","breakfast","egg","Fusion",20,400,26,34,18,5,30,"eggs,3,pcs;whole wheat flour,50,g;onion,30,g;capsicum,30,g;oil,5,ml","egg,gluten","fusion,high_protein","egg","Make two thin rotis.|Cook a masala omelette with onion and capsicum.|Roll the omelette inside a roti with green chutney."),
("pb_banana_shake","Peanut Butter Banana Protein Shake","breakfast,snack","veg","Modern",5,380,22,38,14,5,30,"milk,250,ml;banana,1,pcs;peanut butter,15,g;skimmed milk powder,20,g","dairy,peanut","quick,high_protein,shake","milk","Blend all ingredients with ice.|Serve immediately."),
# ---------------- LUNCH / DINNER ----------------
("rajma_chawal","Rajma Chawal with Onion Salad","lunch,dinner","veg","Punjabi",40,520,20,88,9,15,28,"rajma,60,g;rice,70,g;onion,40,g;tomato,50,g;oil,5,ml;curd,50,g","dairy","budget,comfort","rajma","Soak and pressure-cook rajma.|Simmer in onion-tomato masala.|Serve with steamed rice and salad."),
("chana_masala_roti","Chana Masala with Whole-Wheat Roti","lunch,dinner","veg","North Indian",35,500,22,78,12,17,26,"chickpeas,70,g;whole wheat flour,70,g;onion,40,g;tomato,50,g;oil,5,ml","gluten","budget,fibre","chickpea","Pressure-cook soaked chickpeas.|Cook a masala base and simmer the chickpeas in it.|Serve with fresh rotis."),
("soya_pulao","Soya Chunk Veg Pulao with Raita","lunch,dinner","veg","Indian",30,480,28,70,9,10,24,"soya chunks,35,g;rice,70,g;mixed veg,80,g;curd,80,g;oil,5,ml","soy,dairy","high_protein,one_pot,budget","soy","Soak soya chunks and squeeze dry.|Saute with whole spices and veg; add rice and water.|Cook covered; serve with raita."),
("paneer_burrito_bowl","Paneer Burrito Bowl","lunch,dinner","veg","Mexican-Indian fusion",30,560,30,66,18,13,55,"paneer,80,g;rice,60,g;rajma,40,g;sweet corn,30,g;onion,30,g;tomato,50,g;oil,5,ml","dairy","fusion,high_protein","paneer","Sear spiced paneer cubes.|Layer rice, rajma, corn and fresh salsa.|Top with paneer and a curd-lime dressing."),
("millet_khichdi","Foxtail Millet Khichdi with Kadhi","lunch,dinner","veg","Indian",35,440,17,70,9,9,20,"foxtail millet,60,g;moong dal,30,g;curd,100,g;besan,10,g;mixed veg,60,g","dairy","millet,comfort","millet","Pressure-cook millet, moong and vegetables.|Whisk curd and besan; temper into kadhi.|Serve together."),
("dal_roti_sabzi","Dal Tadka, Roti and Seasonal Sabzi","lunch,dinner","veg","Indian",40,470,19,72,10,12,22,"toor dal,50,g;whole wheat flour,70,g;mixed veg,100,g;oil,5,ml","gluten","budget,comfort","dal","Pressure-cook toor dal; temper with garlic and cumin.|Stir-fry seasonal vegetables.|Serve with rotis."),
("paneer_biryani","Paneer Veg Biryani with Raita","lunch,dinner","veg","Hyderabadi",45,600,28,75,20,6,65,"paneer,90,g;rice,80,g;mixed veg,80,g;curd,80,g;onion,40,g;oil,10,ml","dairy","celebration","paneer","Marinate paneer and veg in spiced curd.|Par-boil the rice.|Layer and dum-cook for 15 min."),
("chicken_curry_roti","Chicken Curry with Roti","lunch,dinner","nonveg","North Indian",40,540,40,50,18,6,60,"chicken,150,g;whole wheat flour,70,g;onion,50,g;tomato,60,g;oil,10,ml","gluten","high_protein","chicken","Brown onions; add ginger-garlic and spices.|Cook chicken in tomato gravy until tender.|Serve with rotis."),
("egg_curry_rice","Egg Curry with Rice","lunch,dinner","egg","Indian",30,520,26,66,16,5,35,"eggs,3,pcs;rice,70,g;onion,50,g;tomato,60,g;oil,10,ml","egg","budget,comfort","egg","Boil and peel the eggs.|Prepare an onion-tomato gravy.|Simmer eggs in the gravy; serve with rice."),
("fish_curry_rice","Coastal Fish Curry with Rice","lunch,dinner","pesc","Coastal Indian",35,500,34,62,12,4,65,"fish,120,g;rice,70,g;onion,40,g;tomato,50,g;coconut milk,30,ml;oil,5,ml","fish","high_protein","fish","Make a coconut-tomato gravy with spices.|Add fish pieces; simmer 8 min.|Serve with rice."),
("soya_tikki_wrap","Soya Tikki Whole-Wheat Wrap","lunch,dinner","veg","Fusion",30,460,28,52,14,9,30,"soya granules,35,g;whole wheat flour,60,g;potato,50,g;onion,30,g;curd,40,g;oil,10,ml","gluten,soy,dairy","fusion,high_protein","soy","Mix soaked soya, boiled potato and spices; shape tikkis.|Pan-roast or air-fry.|Wrap in roti with onion and curd-mint sauce."),
("palak_paneer_roti","Palak Paneer with Roti","lunch,dinner","veg","North Indian",35,520,27,45,26,8,52,"paneer,100,g;spinach,150,g;whole wheat flour,60,g;onion,40,g;oil,10,ml","dairy,gluten","iron_rich","paneer","Blanch and puree the spinach.|Cook with onion-garlic masala; add paneer.|Serve with rotis."),
("pasta_soya_bolognese","Whole-Wheat Pasta with Soya Bolognese","lunch,dinner","veg","Italian fusion",30,500,30,68,11,10,38,"whole wheat pasta,80,g;soya granules,30,g;tomato,100,g;onion,40,g;garlic,5,g;oil,5,ml","gluten,soy","fusion,high_protein","soy","Boil pasta al dente.|Simmer soaked soya in a tomato-garlic sauce with herbs.|Toss and serve."),
("chilli_soya_rice","Chilli Soya with Veg Brown Rice","lunch,dinner","veg","Indo-Chinese",30,480,29,62,12,8,32,"soya chunks,35,g;brown rice,70,g;capsicum,50,g;spring onion,30,g;soy sauce,10,ml;oil,10,ml","soy","indo_chinese,high_protein","soy","Cook brown rice; stir-fry vegetables on high heat.|Toss soya chunks in a soy-chilli sauce.|Serve over rice."),
("millet_pizza","Bajra-Wheat Base Paneer Pizza","lunch,dinner","veg","Fusion",40,520,26,60,19,8,48,"bajra flour,40,g;whole wheat flour,40,g;paneer,60,g;mozzarella,30,g;capsicum,40,g;tomato,50,g","dairy,gluten","fusion,millet","paneer","Knead bajra-wheat dough; rest and roll thin.|Top with tomato sauce, veg, paneer and cheese.|Bake, or cook covered on a tawa."),
("chana_burger","Chana-Oats Patty Burger","lunch,dinner","veg","Fusion",35,480,20,66,14,12,32,"chickpeas,60,g;rolled oats,20,g;burger bun,1,pcs;onion,30,g;curd,30,g;oil,5,ml","gluten,dairy","fusion,fibre","chickpea","Mash chickpeas with oats and spices; shape patties.|Pan-roast or air-fry.|Assemble in a bun with onion and curd sauce."),
("masoor_dal_roti","Masoor Dal with Roti & Salad","lunch,dinner","veg","Indian",30,450,22,70,8,13,20,"masoor dal,60,g;whole wheat flour,70,g;cucumber,60,g;onion,30,g;oil,5,ml","gluten","budget,quick","dal","Cook masoor dal until soft; temper.|Make rotis.|Serve with a cucumber-onion salad."),
("kala_chana_millet_bowl","Kala Chana & Little Millet Bowl","lunch,dinner","veg","Indian",30,470,22,68,10,16,24,"kala chana,70,g;little millet,60,g;cucumber,50,g;tomato,50,g;lemon,0.5,pcs;oil,5,ml","","millet,fibre,budget","chickpea","Pressure-cook soaked kala chana and millet.|Toss with veg, lemon and chaat masala."),
("chicken_tikka_wrap","Chicken Tikka Whole-Wheat Wrap","lunch,dinner","nonveg","Fusion",25,500,42,44,16,5,58,"chicken,150,g;whole wheat flour,60,g;curd,50,g;onion,30,g;oil,5,ml","gluten,dairy","high_protein,fusion","chicken","Marinate chicken in spiced curd; pan-grill or air-fry.|Roll in roti with onion and mint chutney."),
("egg_fried_rice","Indo-Chinese Egg Fried Rice","lunch,dinner","egg","Indo-Chinese",25,480,22,64,14,5,30,"eggs,2,pcs;rice,70,g;mixed veg,80,g;spring onion,30,g;soy sauce,10,ml;oil,10,ml","egg,soy","indo_chinese,budget","egg","Scramble eggs and set aside.|Stir-fry veg and cooked rice with soy sauce.|Fold the eggs back in."),
("fish_tikka_roti","Fish Tikka with Roti & Salad","lunch,dinner","pesc","Indian",30,440,36,40,14,5,68,"fish,130,g;whole wheat flour,50,g;curd,40,g;onion,30,g;oil,5,ml","fish,gluten,dairy","high_protein","fish","Marinate fish in spiced curd.|Grill or air-fry 10 min.|Serve with roti and onion salad."),
("chicken_hakka_noodles","Chicken Hakka Noodles Bowl","lunch,dinner","nonveg","Indo-Chinese",30,520,38,60,12,5,52,"chicken,120,g;whole wheat noodles,80,g;capsicum,40,g;spring onion,30,g;soy sauce,10,ml;oil,10,ml","gluten,soy","indo_chinese,high_protein","chicken","Boil the noodles.|Stir-fry chicken and vegetables.|Toss with soy sauce and noodles."),
# ---------------- SNACKS ----------------
("roasted_chana_chaat","Roasted Chana Chaat","snack","veg","Indian",10,180,10,26,4,8,10,"roasted chana,40,g;onion,20,g;tomato,20,g;lemon,0.25,pcs","","budget,quick","chickpea","Mix everything with chaat masala and lemon."),
("sprouts_chaat","Sprouts Chaat","snack","veg","Indian",10,160,11,24,2,9,12,"sprouted moong,80,g;onion,20,g;tomato,30,g;lemon,0.25,pcs","","budget,quick,fibre","dal","Steam sprouts 5 min; toss with veg, lemon and spices."),
("curd_fruit_bowl","Curd Bowl with Fruit & Seeds","snack","veg","Modern",5,180,10,24,5,3,18,"curd,200,g;banana,0.5,pcs;pumpkin seeds,10,g","dairy","quick","milk","Top curd with sliced fruit and seeds."),
("paneer_tikki_airfryer","Air-Fryer Paneer Tikki","snack","veg","Indian",20,240,15,14,14,3,28,"paneer,70,g;potato,40,g;besan,10,g;oil,3,ml","dairy","air_fryer,high_protein","paneer","Mash paneer, potato, besan and spices; shape tikkis.|Air-fry at 180C for 10 min."),
("oats_pb_shake","Oats Peanut Protein Shake","snack","veg","Modern",5,260,16,28,9,3,22,"milk,200,ml;rolled oats,20,g;peanut butter,10,g;skimmed milk powder,15,g","dairy,peanut","shake,quick","milk","Blend all ingredients until smooth."),
("egg_chaat","Boiled Egg Chaat","snack","egg","Indian",10,180,15,6,10,1,14,"eggs,2,pcs;onion,20,g;tomato,20,g;chaat masala,2,g","egg","quick,high_protein","egg","Chop boiled eggs; toss with onion, tomato and chaat masala."),
("makhana_masala","Roasted Masala Makhana","snack","veg","Indian",10,150,5,20,5,3,15,"makhana,30,g;ghee,3,ml","dairy","light","makhana","Roast makhana in ghee until crisp; season."),
# ---------------- DESSERT ----------------
("protein_mousse","Hung-Curd Chocolate Protein Mousse","dessert","veg","Modern",10,170,12,20,5,2,20,"curd,200,g;cocoa powder,8,g;jaggery,15,g","dairy","high_protein,dessert","milk","Hang curd for 2 hrs; whisk with cocoa and jaggery; chill."),
("oats_banana_brownie","Air-Fryer Oats-Banana Brownie","dessert","veg","Modern",25,220,7,34,7,4,16,"rolled oats,30,g;banana,1,pcs;cocoa powder,8,g;jaggery,10,g;peanut butter,5,g","peanut","air_fryer,dessert","oats","Blend everything; pour into a tin.|Air-fry at 170C for 15 min."),
("ragi_pudding","Ragi Chocolate Pudding","dessert","veg","Millet",15,200,7,32,5,3,14,"ragi flour,25,g;milk,150,ml;jaggery,12,g;cocoa powder,5,g","dairy","millet,dessert","millet","Whisk ragi into milk; cook, stirring, until thick.|Add jaggery and cocoa; chill."),
]


def build() -> None:
    out = []
    for (i, n, sl, d, cu, t, k, p, c, f, fi, co, ing, al, tg, src, st) in T:
        ings = []
        for x in ing.split(";"):
            name, qty, unit = x.split(",")
            ings.append(dict(name=name, qty=float(qty), unit=unit))
        out.append(dict(
            id=i, name=n, slots=sl.split(","), diet=d, cuisine=cu, time_min=t,
            calories=k, protein=p, carbs=c, fat=f, fibre=fi, cost=co,
            ingredients=ings, steps=st.split("|"),
            allergens=[a for a in al.split(",") if a],
            tags=[a for a in tg.split(",") if a], protein_source=src))
    path = pathlib.Path(__file__).resolve().parents[1] / "nourish" / "data" / "recipes.json"
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {len(out)} recipes -> {path}")


if __name__ == "__main__":
    build()
