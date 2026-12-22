"""Small, hand-authored demo catalog. Replace with a licensed movie data source."""
# id, title, year, genres, original short summary
ROWS = [
(1, "Interstellar", 2014, "Science Fiction|Drama|Adventure", "A former pilot joins a distant space mission while trying to preserve his connection with his children."),
(2, "Arrival", 2016, "Science Fiction|Drama|Mystery", "A linguist encounters unfamiliar visitors and must discover how their language changes humanity's understanding of time."),
(3, "The Martian", 2015, "Science Fiction|Adventure", "A stranded astronaut uses ingenuity and science to survive while a rescue effort takes shape."),
(4, "Blade Runner 2049", 2017, "Science Fiction|Mystery|Thriller", "An investigator follows a discovery that unsettles the boundaries between artificial and human life."),
(5, "Inception", 2010, "Science Fiction|Action|Thriller", "A specialist in dream infiltration accepts an assignment that challenges his grip on reality."),
(6, "Dune", 2021, "Science Fiction|Adventure|Action", "A young heir enters a dangerous struggle over a desert planet and a resource central to its civilization."),
(7, "Hidden Figures", 2016, "Drama|History", "Three mathematicians overcome institutional barriers to make important contributions to the American space program."),
(8, "The Imitation Game", 2014, "Drama|History|Thriller", "A mathematician and a team of codebreakers undertake secret wartime work."),
(9, "Moneyball", 2011, "Drama|Sports", "A baseball executive challenges conventional recruitment by relying on statistical analysis."),
(10, "The Social Network", 2010, "Drama|Technology", "The creation of a social networking company strains friendships and leads to competing claims over its success."),
(11, "The Grand Budapest Hotel", 2014, "Comedy|Adventure", "A hotel employee and his mentor become caught up in a dispute over a valuable inheritance."),
(12, "The Intern", 2015, "Comedy|Drama", "A retiree starts an internship at a growing company and forms an unexpected friendship."),
(13, "Little Miss Sunshine", 2006, "Comedy|Drama", "A family makes a chaotic road trip to support a child's unlikely ambition."),
(14, "About Time", 2013, "Romance|Comedy|Drama", "A young man discovers an unusual family ability and learns what matters in his relationships."),
(15, "Pride & Prejudice", 2005, "Romance|Drama", "Two people navigating social expectations reconsider their initial impressions of each other."),
(16, "La La Land", 2016, "Romance|Music|Drama", "An aspiring actress and a jazz musician balance a developing romance with their career dreams."),
(17, "Knives Out", 2019, "Mystery|Comedy|Crime", "A detective investigates the death of an author in a family with many competing secrets."),
(18, "The Prestige", 2006, "Mystery|Thriller|Drama", "Two rival stage magicians pursue increasingly ambitious illusions at mounting personal cost."),
(19, "Ocean's Eleven", 2001, "Crime|Comedy|Thriller", "A skilled ensemble assembles for an elaborate fictional casino caper."),
(20, "Spider-Man: Into the Spider-Verse", 2018, "Animation|Action|Adventure", "A teenager discovers extraordinary powers and meets heroes from other dimensions."),
(21, "Coco", 2017, "Animation|Music|Adventure", "A young musician journeys into a colorful world and explores the history of his family."),
(22, "Soul", 2020, "Animation|Music|Drama", "A musician reconsiders his ambitions and finds meaning in ordinary experiences."),
(23, "The Secret Life of Walter Mitty", 2013, "Adventure|Comedy|Drama", "A daydreamer leaves his predictable routine to recover a missing photograph."),
(24, "Edge of Tomorrow", 2014, "Science Fiction|Action|Adventure", "A soldier experiences a repeating day and develops new skills through repeated attempts."),
]
MOVIES = [{"id": i, "title": t, "year": y, "genres": g.split("|"), "description": d} for i,t,y,g,d in ROWS]
BY_ID = {m["id"]: m for m in MOVIES}
