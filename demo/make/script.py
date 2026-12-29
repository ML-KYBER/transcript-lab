TITLE = "Lumavik Q3 2026"

CAST = {
    "ingrid": {"name": "Ingrid Dahl", "role": "Head of Investor Relations, Lumavik", "voice": "bf_emma", "speed": 1.0, "line": "room"},
    "marcus": {"name": "Marcus Lindqvist", "role": "CEO, Lumavik", "voice": "bm_george", "speed": 0.96, "line": "room"},
    "helena": {"name": "Helena Brandt", "role": "CFO, Lumavik", "voice": "af_bella", "speed": 1.0, "line": "room"},
    "tom": {"name": "Tom Okafor", "role": "Analyst, Harbour Street Research", "voice": "am_michael", "speed": 1.05, "line": "phone"},
    "sara": {"name": "Sara Whitfield", "role": "Analyst, Calder Finch", "voice": "af_sarah", "speed": 1.02, "line": "phone"},
}


def line(say, spoken=None, clean=..., **extra):
    spoken = say if spoken is None else spoken
    return dict(say=say, spoken=spoken, clean=spoken if clean is ... else clean, **extra)


def turn(who, *lines, **extra):
    return dict(who=who, lines=list(lines), **extra)


CALL = [
    turn(
        "ingrid",
        line("Good morning, everyone, and welcome to Loomavik's presentation of the third quarter of twenty twenty-six.",
             "Good morning, everyone, and welcome to Lumavik's presentation of the third quarter of 2026."),
        line("My name is Ingrid Dahl, and I'm head of investor relations."),
        line("With me today are our C E O, Marcus Lindkvist, and our C F O, Helena Brandt.",
             "With me today are our CEO, Marcus Lindqvist, and our CFO, Helena Brandt."),
        line("Marcus will start with the highlights, Helena will go through the numbers, and after that we'll open the line for Q and A.",
             "Marcus will start with the highlights, Helena will go through the numbers, and after that we'll open the line for Q&A."),
        line("Marcus, please go ahead."),
    ),
    turn(
        "marcus",
        line("Thank you, Ingrid, and good morning."),
        line("Uh, the third quarter was a strong one for Loomavik.",
             "Uh, the third quarter was a strong one for Lumavik.",
             "The third quarter was a strong one for Lumavik."),
        line("Revenue grew fourteen percent to four hundred and twelve million euros, and we, we saw growth in both Systems and Service.",
             "Revenue grew 14% to 412 million euros, and we, we saw growth in both Systems and Service.",
             "Revenue grew 14% to 412 million euros, and we saw growth in both Systems and Service.",
             trap="restart"),
        line("Demand for large heat pumps in district heating remains high, especially in Germany and Poland."),
        line("Order intake was four hundred and sixty-eight million euros, which gives a book-to-bill of one point one four, "
             "and the order backlog passed one point two four billion euros for the first time.",
             "Order intake was 468 million euros, which gives a book-to-bill of 1.14, "
             "and the order backlog passed 1.24 billion euros for the first time.",
             para=True),
        line("In July we closed the acquisition of Kestrahna, the controls software company in Gdansk.",
             "In July we closed the acquisition of Kestrana, the controls software company in Gdansk.",
             para=True, trap="name"),
        line("The integration is on plan, and the first Loomavik units with Kestrahna controls will ship in Q one twenty-seven.",
             "The integration is on plan, and the first Lumavik units with Kestrana controls will ship in Q1 '27.",
             trap="notation"),
        line("Um, we have also decided to expand the plant in Olborg.",
             "Um, we have also decided to expand the plant in Aalborg.",
             "We have also decided to expand the plant in Aalborg.",
             para=True),
        line("The new line adds capacity for about forty large units a year and will be ready by the summer of twenty twenty-seven.",
             "The new line adds capacity for about 40 large units a year and will be ready by the summer of 2027."),
        line("On that basis we are raising our revenue guidance for the full year, and Helena will come back to that.", para=True),
        line("Helena."),
    ),
    turn(
        "helena",
        line("Thank you, Marcus."),
        line("Let me start with revenue."),
        line("Systems revenue was two hundred and eighty-seven million euros, up from two hundred and forty-six million last year, "
             "and Service revenue was one hundred and twenty-five million, up from one hundred and fifteen million.",
             "Systems revenue was 287 million euros, up from 246 million last year, "
             "and Service revenue was 125 million, up from 115 million.",
             trap="numbers"),
        line("So total revenue was four hundred and twelve million euros, compared with three hundred and sixty-one million "
             "in the third quarter of twenty twenty-five.",
             "So total revenue was 412 million euros, compared with 361 million in the third quarter of 2025."),
        line("Ee-bit-dah came in at sixty-one point eight million euros, a margin of fourteen, sorry, fifteen percent, "
             "which is one hundred and eighty basis points above last year.",
             "EBITDA came in at 61.8 million euros, a margin of 14, sorry, 15%, which is 180 basis points above last year.",
             "EBITDA came in at 61.8 million euros, a margin of 15%, which is 180 basis points above last year.",
             para=True, trap="correction"),
        line("The improvement comes from better pricing in Systems and from a higher share of service contracts."),
        line("Free cash flow was thirty-eight million euros, and net debt ended at one point three times ee-bit-dah, "
             "which includes the payment for Kestrahna.",
             "Free cash flow was 38 million euros, and net debt ended at 1.3 times EBITDA, which includes the payment for Kestrana."),
        line("Turning to the outlook.", para=True),
        line("We now expect revenue for the full year of one point five eight to one point six two billion euros, "
             "up from one point five five to one point six zero billion.",
             "We now expect revenue for the full year of 1.58 to 1.62 billion euros, up from 1.55 to 1.60 billion."),
        line("The margin range of fourteen to fifteen percent stays where it was, so the margin guidance is",
             "The margin range of 14 to 15% stays where it was, so the margin guidance is"),
        line("unchanged.", trap="gate", gate=True, join=True, gap=0.5),
        line("And with that, back to you, Ingrid.", para=True),
    ),
    turn(
        "ingrid",
        line("Thank you, Helena."),
        line("We'll now take questions."),
        line("The first question comes from Tom Okafor at Harbour Street Research."),
        line("Tom, please go ahead."),
    ),
    turn(
        "tom",
        line("Yes, hi, good morning, and thanks for taking my questions."),
        line("Uh, I have two questions, please.", clean="I have two questions, please."),
        line("First, on the backlog."),
        line("You mentioned one point two four billion.", "You mentioned 1.24 billion."),
        line("How much of that is for delivery in twenty twenty-seven?", "How much of that is for delivery in 2027?"),
        line("And second, there was a report about a large order in the United States, worth U S D thirty million.",
             "And second, there was a report about a large order in the United States, worth USD 30 million.",
             trap="notation"),
        line("Can you confirm that?"),
    ),
    turn(
        "marcus",
        line("Thanks, Tom."),
        line("On the backlog, a bit more than half is for delivery next year, so around six hundred and fifty million euros.",
             "On the backlog, a bit more than half is for delivery next year, so around 650 million euros."),
    ),
    turn("tom", line("Okay.", trap="interjection"), gap=0.12, level=-5.0),
    turn(
        "marcus",
        line("The rest runs into twenty twenty-eight and twenty twenty-nine, mostly the large German projects.",
             "The rest runs into 2028 and 2029, mostly the large German projects."),
        line("On the American order, uh, yes, we can confirm it.",
             clean="On the American order, yes, we can confirm it."),
        line("It is a district energy project in Minnesota."),
        line("Helena, will you take that?"),
        gap=0.18,
    ),
    turn(
        "helena",
        line("Sure."),
        line("The contract value is about thirty-two million dollars, and we expect to book it in the fourth quarter.",
             "The contract value is about 32 million dollars, and we expect to book it in the fourth quarter.",
             "The contract value is about $32 million, and we expect to book it in the fourth quarter.",
             trap="notation"),
    ),
    turn(
        "tom",
        line("And is that, sorry, is that at group margin?",
             clean="And is that at group margin?", trap="overlap"),
        over=0.75,
    ),
    turn(
        "helena",
        line("Slightly below in the first year, because of the startup costs, "
             "but in line with the group over the life of the contract."),
    ),
    turn(
        "tom",
        line("Understood."),
        line("And one more, if I may."),
        line("The expansion in Olborg, what is the investment, and is it inside the cap-ex guidance?",
             "The expansion in Aalborg, what is the investment, and is it inside the capex guidance?"),
    ),
    turn(
        "helena",
        line("The investment is forty-five million euros over two years, about fifteen million of it this year, "
             "and yes, it is inside the guidance of four percent of revenue.",
             "The investment is 45 million euros over two years, about 15 million of it this year, "
             "and yes, it is inside the guidance of 4% of revenue."),
    ),
    turn("tom", line("Perfect."), line("Thank you.")),
    turn(
        "ingrid",
        line("Thank you, Tom."),
        line("The next question comes from Sara Whitfield at Calder Finch."),
        line("Sara, please go ahead."),
    ),
    turn(
        "sara",
        line("Good morning."),
        line("Thank you."),
        line("Um, I have a question on Kestrahna.", "Um, I have a question on Kestrana.", "I have a question on Kestrana."),
        line("What did it contribute to revenue in the quarter, and what should we expect for the margin once the integration is done?"),
    ),
    turn(
        "helena",
        line("Kestrahna contributed nine million euros in the quarter, so organic growth was a little under twelve percent.",
             "Kestrana contributed 9 million euros in the quarter, so organic growth was a little under 12%."),
        line("On margin, software has a higher margin than our hardware,"),
    ),
    turn("sara", line("Right.", trap="interjection"), gap=0.1, level=-5.0),
    turn(
        "helena",
        line("so over time it helps, but in twenty twenty-six the integration costs take that away.",
             "so over time it helps, but in 2026 the integration costs take that away."),
        line("We don't expect a net effect on the margin before the second half of twenty twenty-seven.",
             "We don't expect a net effect on the margin before the second half of 2027."),
        gap=0.15,
    ),
    turn(
        "sara",
        line("That's clear."),
        line("And a follow-up on Poland, if I may."),
        line("You said demand is high there."),
        line("Is there any risk from the subsidy changes that were discussed?"),
    ),
    turn(
        "marcus",
        line("We follow that closely."),
        line("The scheme for district heating was confirmed in September, and it runs until the end of twenty twenty-nine, "
             "so we do not see a risk for the projects in our backlog.",
             "The scheme for district heating was confirmed in September, and it runs until the end of 2029, "
             "so we do not see a risk for the projects in our backlog."),
        line("For new orders, the customers tell us they will go ahead, uh, with or without the top-up.",
             "For new orders, the customers tell us they will go ahead, uh, with or without the top-up.",
             "For new orders, the customers tell us they will go ahead, with or without the top-up."),
        line("So, no, we are not concerned."),
    ),
    turn("sara", line("Great."), line("Thank you very much.")),
    turn(
        "ingrid",
        line("Thank you, Sara."),
        line("There are no more questions on the line, so that concludes today's call."),
        line("The presentation and the report are available on our website, and the next report, for the fourth quarter, "
             "is due on the ninth of February twenty twenty-seven.",
             "The presentation and the report are available on our website, and the next report, for the fourth quarter, "
             "is due on the 9th of February 2027."),
        line("Thank you for joining, and have a good day."),
    ),
]
