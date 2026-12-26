import unittest
from parser import _outcome

# takes solo/duo/trioShowdown and ranks 1-10/1-5/1-4
def make_battle(mode, rank):
    return {"mode": mode, "type": "ranked", "rank": rank, "trophyChange": -1}

# takes victory/draw/defeat 
def make_3v3(result):
    return {"result": result}

def make_entry(mode, tag="#ME", brawler="SIRIUS", rank=None, result=None,
               teams=False, star=None):
    me = {"tag": tag, "brawler": {"name": brawler}}
    other = {"tag": "#OTHER", "brawler": {"name": "EDGAR"}}

    battle = {"mode": mode, "type": "ranked", "rank": rank, "result": result}

    if teams:
        battle["teams"] = [[me], [other]]
    else:
        battle["players"] = [other, me]

    if star is not None:
        battle["starPlayer"] = {"tag": star}

    return {"battleTime": "20260825T174003.000Z",
            "event": {"map": "Ghost Point"},
            "battle": battle}

class TestParser(unittest.TestCase):

    def test_showdown_outcomes(self):
        cases = [

            # test far boundries for soloShowdown
            (make_battle("soloShowdown", 10), "loss"),
            (make_battle("soloShowdown", 1), "win"),

            # test middle boundries for soloShowdown
            (make_battle("soloShowdown", 4), "win"), 
            (make_battle("soloShowdown", 5), "draw"),
            (make_battle("soloShowdown", 6), "loss"),

            # test far boundries for duoShowdown
            (make_battle("duoShowdown", 5), "loss"),
            (make_battle("duoShowdown", 1), "win"),

            # test middle boundries for duoShowdown
            (make_battle("duoShowdown", 2), "win"),
            (make_battle("duoShowdown", 3), "draw"),
            (make_battle("duoShowdown", 4), "loss"),

            # test far boundries for trioShowdown
            (make_battle("trioShowdown", 4), "loss"),
            (make_battle("trioShowdown", 1), "win"),

            # test middle boundries for trioShowdown
            (make_battle("trioShowdown", 2), "win"),
            (make_battle("trioShowdown", 3), "draw"),
        ]

        for battle, expected in cases:
            with self.subTest(battle=battle):
                self.assertEqual(_outcome(battle), expected)

    def test_3v3_outcomes(self):
        cases = [
                
            (make_3v3("victory"), "win"),
            (make_3v3("draw"), "draw"),
            (make_3v3("defeat"), "loss")
        ]

        for result, expected in cases:
            with self.subTest(result=result):
                self.assertEqual(_outcome(result), expected)

    def test_invalid(self):
        cases = [
            # unknown mode 
            (make_3v3("hey"), None),
            (make_battle("bounty", 2), None),

            # above boundries and invalid values
            # soloshown
            (make_battle("soloShowdown", 11), None),
            (make_battle("soloShowdown", 0), None),
            (make_battle("duoShowdown", 10), None),

            # duoshowdown
            (make_battle("duoShowdown", 6), None),
            (make_battle("duoShowdown", 0), None),

            # trioshowdown
            (make_battle("trioShowdown", 5), None),
            (make_battle("trioShowdown", 0), None),
        ]

        for battle, expected in cases:
            with self.subTest(battle=battle):
                self.assertIsNone(_outcome(battle), expected)

    def test_parse_battle(self):



if __name__ == "__main__":
    unittest.main()
