"""Practice-mode answers: ready-made, fictional sample plans picked by keyword.

Each answer is a full plan an educator could use right away. Top-level lines are
"Label: detail". Lines that start with two spaces are sub-items of the line above
them. The /compare view shows only the top-level lines, so three roles fit on screen.
Everything here is sample content. None of it comes from a real district.
"""
from __future__ import annotations

# Plain keyword matching, first match wins, so specific topics come before broad ones.
# Multi-word keywords work ("classroom management"). Hyphens split words ("well-being" -> "well being").
MOCK_INTENTS = (
    ("fractions", "fractions lesson planning", ("fractions", "fraction")),
    ("communication", "a message to families or staff", ("email", "letter", "newsletter", "parent", "parents",
                                                     "family", "families", "announcement", "message")),
    ("training", "staff training", ("training", "workshop", "professional development", "pd", "coaching",
                                    "onboarding")),
    ("budget", "budget and resources", ("budget", "funding", "grant", "cost", "costs", "spending", "spend",
                                        "resources")),
    ("assessment", "quizzes, tests and grading", ("quiz", "quizzes", "test", "tests", "exam", "exams", "rubric",
                                                  "rubrics", "grading", "assessment", "assessments", "feedback")),
    ("behavior", "classroom behavior and routines", ("behavior", "behaviour", "classroom management", "routine",
                                                     "routines", "noisy", "settle", "disruptive", "rules")),
    ("reading", "reading and writing", ("reading", "literacy", "phonics", "comprehension", "book", "books",
                                        "novel", "story", "writing", "essay", "essays", "paragraph")),
    ("science", "science lesson planning", ("science", "experiment", "experiments", "lab", "ecosystem",
                                            "water cycle", "weather")),
    ("wellbeing", "student well-being", ("wellbeing", "well being", "stress", "anxiety", "mental health",
                                         "kindness", "bullying", "sel", "emotions", "friendship")),
    ("lesson", "lesson planning", ("lesson", "lessons", "unit", "activity", "activities", "classroom",
                                   "homework")),
)


MOCK_GUIDANCE = {
    "fractions": {
        "teacher": (
            "Learning goal: students explain why two fractions can name the same amount, like 1/2 and 2/4.\n"
            "Lesson outline (45 min):\n"
            "  - Warm-up (5 min): fold a paper strip in half, then in half again. What do you notice?\n"
            "  - Teach (10 min): line up 1/2, 2/4 and 4/8 strips and show they cover the same length.\n"
            "  - Practice (20 min): pairs build 3/4 and 6/8 with strips and explain why they match.\n"
            "  - Wrap-up (10 min): each student writes one pair of equal fractions on an exit ticket.\n"
            "Materials: equal-length paper strips, scissors, colored pencils, exit-ticket slips.\n"
            "Extra help: start with halves and quarters only, and let students fold before they write.\n"
            "Extra challenge: find three fractions equal to 2/3 and explain the pattern.\n"
            "Quick quiz:\n"
            "  1. Is 2/4 equal to 1/2? Draw it to show why. (Answer: yes)\n"
            "  2. Fill in the blank: 3/4 = ?/8 (Answer: 6)\n"
            "  3. Which is bigger, 1/3 or 2/6? (Answer: they are equal)\n"
            "Discussion prompt: two friends cut the same pizza differently. Can they still eat the same amount?"
        ),
        "principal": (
            "Goal: try the equal-fractions lesson with one grade before sharing it across the school.\n"
            "Two-week pilot:\n"
            "  - Week 1: the grade-level team plans the lesson together and makes the strip kits.\n"
            "  - Week 2: every class in that grade teaches it and uses the same exit ticket.\n"
            "  - End of week 2: the team meets for 30 minutes to compare results and adjust.\n"
            "Staff support: one shared planning period, ready-made slides, and one peer classroom visit.\n"
            "What to check: the share of correct exit tickets per class, not individual student names.\n"
            "Note to staff: our grade-level team is trying a new fractions lesson next week. Drop in and watch!\n"
            "Decision point: share with other grades if most classes improved and teachers want to keep it."
        ),
        "superintendent": (
            "Goal: decide whether the fractions approach is ready for more schools.\n"
            "Checklist before expanding:\n"
            "  - The math curriculum lead confirms it fits the approved framework.\n"
            "  - Every school has strip kits, or the budget to make them.\n"
            "  - Teachers get at least one planning period to prepare.\n"
            "Evidence to review: combined pilot results across classrooms, plus teacher feedback.\n"
            "Timeline: pilot this term, review at the end of term, decide on expansion next term.\n"
            "Risks: uneven materials between schools and too little planning time.\n"
            "Board update: one paragraph covering results, cost, and the recommended next step."
        ),
    },
    "general": {
        "teacher": (
            "Learning goal: write one sentence that starts \"Students will be able to...\".\n"
            "Lesson outline (45 min):\n"
            "  - Hook (5 min): a question, picture, or short story that connects to students' lives.\n"
            "  - Model (10 min): show one worked example and think out loud.\n"
            "  - Practice (20 min): students try it in pairs, then on their own.\n"
            "  - Check (10 min): a 3-question exit ticket.\n"
            "Extra help: sentence starters, a worked example to keep on the desk, and a smaller first task.\n"
            "Extra challenge: ask students to create their own example and explain it to a partner.\n"
            "Next step: sort exit tickets into got it, almost, and not yet to plan tomorrow's groups.\n"
            "Discussion prompt: where might you use this outside school?"
        ),
        "principal": (
            "Goal: agree on one shared target and test the idea with one staff team first.\n"
            "Rollout plan:\n"
            "  - Month 1: one team pilots it and records what worked.\n"
            "  - Month 2: the team shares results at a staff meeting.\n"
            "  - Month 3: decide whether to expand, adjust, or stop.\n"
            "Staff support: name an owner, protect planning time, and collect short teacher feedback.\n"
            "What to check: one simple school-level measure, reviewed before expanding.\n"
            "Decision point: expand only if the measure improved and staff found it workable."
        ),
        "superintendent": (
            "Goal: decide whether this idea supports an approved district priority.\n"
            "Checklist before starting:\n"
            "  - Which approved priority does it support?\n"
            "  - Which schools have the staff, time and materials to try it?\n"
            "  - Who owns it, and what is the budget limit?\n"
            "Fairness check: compare access across schools using combined data, not individual records.\n"
            "Timeline: small pilot first, a review point, then a decision on a wider rollout.\n"
            "Board update: the goal, the cost, the pilot results, and the recommendation."
        ),
    },
    "lesson": {
        "teacher": (
            "Learning goal: one clear sentence on what students will know or do by the end.\n"
            "Lesson outline (50 min):\n"
            "  - Warm-up (5 min): a quick review question from last lesson.\n"
            "  - Teach (10 min): model the new idea with one clear example.\n"
            "  - Guided practice (10 min): solve one together, with students explaining each step.\n"
            "  - Independent practice (15 min): students work alone while you check in with small groups.\n"
            "  - Exit ticket (10 min): three short questions.\n"
            "Materials: slides or board notes, a practice sheet, exit-ticket slips.\n"
            "Extra help: a worked example, sentence starters, and fewer questions with the same goal.\n"
            "Extra challenge: an open-ended problem or a \"spot the mistake\" task.\n"
            "Homework idea: three practice questions plus one question to ask at home.\n"
            "Next step: regroup tomorrow based on exit-ticket results."
        ),
        "principal": (
            "Goal: share a strong lesson structure with one grade-level team first.\n"
            "Rollout plan:\n"
            "  - Week 1: model the lesson structure at a team meeting.\n"
            "  - Weeks 2-3: each teacher tries it at least twice.\n"
            "  - Week 4: peer visits and a short debrief.\n"
            "Staff support: a short planning block and one peer observation for each teacher.\n"
            "What to check: exit-ticket trends by class, not individual student records.\n"
            "Decision point: roll it out school-wide if the team sees progress and wants to keep it."
        ),
        "superintendent": (
            "Goal: confirm the lesson approach fits the approved curriculum framework.\n"
            "Checklist before scaling:\n"
            "  - The curriculum owner has reviewed and approved it.\n"
            "  - Every school has the materials and planning time it needs.\n"
            "  - Teachers have a sample lesson and a short guide.\n"
            "Fairness check: make sure smaller or under-resourced schools are not left behind.\n"
            "Timeline: name a curriculum owner and a review date before scaling.\n"
            "Board update: what changed, why, and how the district will measure it."
        ),
    },
    "communication": {
        "teacher": (
            "Purpose: tell families clearly what is happening and what you need from them.\n"
            "Draft message:\n"
            "  - Hello families! Next week our class is celebrating [event] from [date] to [date].\n"
            "  - Your child will [what they will do]. Please [one clear ask] by [date].\n"
            "  - Questions? Reply to this message, or reach me [best time to contact].\n"
            "Tone tips: short sentences, no jargon, and a friendly first line.\n"
            "Privacy: never mention individual students in a message sent to the whole class.\n"
            "Translations: check which home languages your families use and ask the office for help.\n"
            "Follow-up: send a short reminder two days before, and keep a copy of what you sent."
        ),
        "principal": (
            "Purpose: state what is changing, why, and when, in under 150 words.\n"
            "Draft message:\n"
            "  - Dear families, starting [date], our school will [change].\n"
            "  - We are doing this because [one clear reason that helps students].\n"
            "  - Here is what it means for you: [one or two practical details].\n"
            "Staff first: brief staff the day before so they can answer family questions the same way.\n"
            "Channels: email, the school website, and a printed copy for families without internet.\n"
            "Follow-up: track the questions you get and post a short FAQ within a week."
        ),
        "superintendent": (
            "Purpose: one clear, consistent district message every school can reuse.\n"
            "Draft message:\n"
            "  - Dear families and staff, the district is [change] starting [date].\n"
            "  - Why: [reason linked to an approved district priority].\n"
            "  - What happens next: [timeline and where to find more information].\n"
            "Fairness check: plan translations and accessible formats for every family.\n"
            "Approval: route the final text through the communications owner before release.\n"
            "Follow-up: give principals a short FAQ so every school answers the same way."
        ),
    },
    "training": {
        "teacher": (
            "Session focus: pick one strategy you can try in class the very next day.\n"
            "How to get the most from it:\n"
            "  - Before: write down one challenge you want help with.\n"
            "  - During: practice the strategy with a colleague using a made-up scenario.\n"
            "  - After: try it in one lesson within a week.\n"
            "Reflection: note what worked, what didn't, and one change you'll make.\n"
            "Share back: bring one example to your next team meeting."
        ),
        "principal": (
            "Goal: run a short, practical session staff can use the next day.\n"
            "Session plan (45 min):\n"
            "  - Model (10 min): show the strategy in action.\n"
            "  - Practice (20 min): staff rehearse in pairs with made-up scenarios.\n"
            "  - Plan (15 min): each teacher plans when they'll use it this week.\n"
            "Follow-up: pair staff for coaching and protect time for it.\n"
            "What to check: short anonymous feedback, plus a check-in after 4 weeks.\n"
            "Decision point: keep, adjust, or replace the strategy based on what staff report."
        ),
        "superintendent": (
            "Goal: tie the training to one approved district priority.\n"
            "Checklist:\n"
            "  - Every school can release staff, with cover or schedule time.\n"
            "  - There is one owner and a district training calendar.\n"
            "  - Materials are shared so every school gets the same quality.\n"
            "What to measure: completion rates and combined impact measures, not individual results.\n"
            "Timeline: train a first group, gather feedback, then roll out more widely.\n"
            "Board update: who was trained, what it cost, and early signs of impact."
        ),
    },
    "budget": {
        "teacher": (
            "Goal: spend a small classroom budget where it helps learning most.\n"
            "Steps:\n"
            "  - List what you need and how each item helps students learn.\n"
            "  - Mark each item must-have or nice-to-have.\n"
            "  - Check for a free or shared option first, like the library or school supplies.\n"
            "Sample split:\n"
            "  - 50%: reusable materials used every week, like mini whiteboards.\n"
            "  - 30%: books or games for students who finish early.\n"
            "  - 20%: kept back for needs you discover mid-year.\n"
            "Evidence: decide how you'll know it helped, like more students finishing practice work.\n"
            "Paperwork: keep receipts and follow your school's purchasing rules."
        ),
        "principal": (
            "Goal: rank spending requests against the school's improvement goals.\n"
            "Process:\n"
            "  - Ask each team for its top priority with a cost estimate.\n"
            "  - Score each request: does it support a school goal, and how many students does it reach?\n"
            "  - Fund the highest scores first and keep a small reserve.\n"
            "Fairness check: make sure every grade and program gets a fair hearing.\n"
            "Accountability: report spending and results at the next review point.\n"
            "Note to staff: budget requests are due [date]. One priority per team, with a cost estimate."
        ),
        "superintendent": (
            "Goal: link spending to approved priorities and allowed funding sources.\n"
            "Checklist:\n"
            "  - Finance has reviewed the plan and confirmed the funding source.\n"
            "  - There is a clear budget ceiling and an owner.\n"
            "  - There is a mid-year check to move money if needs change.\n"
            "Fairness check: compare per-school allocations using combined data.\n"
            "Risks: one-time money paying for ongoing costs, and uneven access between schools.\n"
            "Board update: what was funded, why, and what results to expect."
        ),
    },
    "assessment": {
        "teacher": (
            "Goal: check what students learned and decide what to teach next.\n"
            "Sample quiz (5 questions):\n"
            "  1. One recall question: define or name the key idea.\n"
            "  2. One example question: give an example of the idea.\n"
            "  3. One apply question: use the idea to solve a new problem.\n"
            "  4. One spot-the-mistake question: find and fix an error.\n"
            "  5. One explain question: tell a classmate why your answer is right.\n"
            "Simple rubric (3 levels):\n"
            "  - Got it: correct answers with a clear explanation.\n"
            "  - Almost: mostly correct, but the explanation is missing or unclear.\n"
            "  - Not yet: needs reteaching in a small group.\n"
            "Feedback tip: one thing done well and one next step, in student-friendly words.\n"
            "Next step: regroup students by rubric level for tomorrow's practice."
        ),
        "principal": (
            "Goal: use common quizzes so teams can compare progress and share ideas.\n"
            "Plan:\n"
            "  - Each grade team writes one short common quiz per unit.\n"
            "  - Teams use the same simple rubric so results mean the same thing.\n"
            "  - Teams meet for 30 minutes after each quiz to plan reteaching.\n"
            "What to check: class-level results, not individual student scores, at staff meetings.\n"
            "Staff support: protect meeting time and share a quiz template.\n"
            "Watch out: keep it short so testing doesn't take time away from teaching."
        ),
        "superintendent": (
            "Goal: make sure assessments across schools are fair, useful, and not excessive.\n"
            "Checklist:\n"
            "  - Assessments line up with the approved curriculum.\n"
            "  - Grading guidance is consistent across schools.\n"
            "  - Total testing time is reasonable for each grade.\n"
            "What to measure: combined results by school and grade, never individual student data in reports.\n"
            "Privacy: confirm who can see student-level results and how long they are kept.\n"
            "Board update: trends, gaps between schools, and the support planned."
        ),
    },
    "behavior": {
        "teacher": (
            "Goal: build calm, predictable routines so more time goes to learning.\n"
            "Routine to teach this week:\n"
            "  - Entry: students come in, pick up a starter task, and begin within 2 minutes.\n"
            "  - Attention signal: one clear signal, like a raised hand or a chime, practiced daily.\n"
            "  - Transitions: a 60-second countdown with clear steps on the board.\n"
            "Positive focus: notice and name good behavior more often than you correct.\n"
            "When a student struggles: a quiet private word first, then a short reset space if needed.\n"
            "After lunch: start with a 3-minute calm-down activity, like breathing or quiet reading.\n"
            "Check: count how long it takes to start the lesson, and track it for two weeks."
        ),
        "principal": (
            "Goal: shared expectations so students hear the same message in every room.\n"
            "Plan:\n"
            "  - Agree on three simple school-wide expectations with staff.\n"
            "  - Teach and practice them in every class during the first week.\n"
            "  - Recognize students who follow them, school-wide.\n"
            "Staff support: a short session on routines, and a colleague to call for support.\n"
            "What to check: incident trends by month and location, not named students, at staff meetings.\n"
            "Families: share the three expectations in the next newsletter."
        ),
        "superintendent": (
            "Goal: a positive, consistent approach to behavior across the district.\n"
            "Checklist:\n"
            "  - The approach matches approved district policy.\n"
            "  - Every school has training and a support contact.\n"
            "  - Responses are fair for every student group.\n"
            "Fairness check: review combined data by school and student group for uneven patterns.\n"
            "Privacy: reports use combined numbers only, never individual records.\n"
            "Board update: trends, the support provided, and next steps."
        ),
    },
    "reading": {
        "teacher": (
            "Learning goal: students find the main idea of a short text and back it up with details.\n"
            "Lesson outline (45 min):\n"
            "  - Warm-up (5 min): show a picture and ask, \"What is this mostly about?\"\n"
            "  - Model (10 min): read a short passage aloud and think out loud to find the main idea.\n"
            "  - Practice (20 min): pairs read a new passage and highlight the main idea plus two details.\n"
            "  - Share (10 min): pairs explain their choice to another pair.\n"
            "Materials: two short passages at different reading levels, highlighters, a graphic organizer.\n"
            "Extra help: a shorter passage, read aloud together, with a fill-in-the-blank organizer.\n"
            "Extra challenge: write a one-sentence summary and a title for the passage.\n"
            "Writing link: students write one paragraph: main idea, two details, closing sentence.\n"
            "Quick check: \"What is the main idea? Which detail proves it?\""
        ),
        "principal": (
            "Goal: a school-wide reading push that builds daily reading habits.\n"
            "Plan:\n"
            "  - 15 minutes of daily independent reading in every class.\n"
            "  - A reading week with author visits or book swaps.\n"
            "  - Classroom libraries refreshed with books students want to read.\n"
            "Staff support: share quick strategies for reading conferences.\n"
            "What to check: class-level reading progress at each check-in point.\n"
            "Families: send home a short tip sheet on reading together for 10 minutes a night."
        ),
        "superintendent": (
            "Goal: strengthen reading across the district with an approved approach.\n"
            "Checklist:\n"
            "  - The approach matches the approved literacy framework.\n"
            "  - Every school has enough books at the right levels.\n"
            "  - Teachers have training in the core strategies.\n"
            "Fairness check: compare book access and reading support across schools.\n"
            "What to measure: combined reading progress by school and grade.\n"
            "Board update: progress, the gaps found, and the resources needed."
        ),
    },
    "science": {
        "teacher": (
            "Learning goal: students explain a science idea using what they observe.\n"
            "Lesson outline (50 min):\n"
            "  - Hook (5 min): show something surprising and ask \"Why do you think that happened?\"\n"
            "  - Predict (5 min): students write what they think will happen.\n"
            "  - Investigate (25 min): small groups run a simple, safe experiment and record results.\n"
            "  - Explain (15 min): groups compare their prediction with what happened.\n"
            "Sample experiment: put a clear lid over a warm cup of water and watch droplets form (water cycle).\n"
            "Safety: go over the safety rules first, and use only safe, everyday materials.\n"
            "Extra help: a recording sheet with pictures and sentence starters.\n"
            "Extra challenge: change one thing in the experiment and predict the new result.\n"
            "Quick check: \"What did you observe? What does it tell us?\""
        ),
        "principal": (
            "Goal: more hands-on science in every grade.\n"
            "Plan:\n"
            "  - Each grade runs at least one hands-on investigation per unit.\n"
            "  - Shared science kits are stored centrally with a sign-out sheet.\n"
            "  - A science showcase at the end of term for families.\n"
            "Staff support: a short session on running safe experiments, plus ready-made lesson plans.\n"
            "Safety: make sure every teacher knows the school's lab safety rules.\n"
            "What to check: teacher feedback and student work samples each term."
        ),
        "superintendent": (
            "Goal: every school can offer hands-on science, not just the best-equipped ones.\n"
            "Checklist:\n"
            "  - Lessons match the approved science standards.\n"
            "  - Every school has basic kits and a safe space for experiments.\n"
            "  - Safety training is complete for teachers who run experiments.\n"
            "Fairness check: compare equipment and lab access across schools.\n"
            "Budget: plan for consumables that need replacing every year.\n"
            "Board update: access across schools, costs, and student outcomes."
        ),
    },
    "wellbeing": {
        "teacher": (
            "Goal: help students feel safe, calm, and ready to learn.\n"
            "Daily routines:\n"
            "  - Morning check-in: students pick a color or emoji for how they feel. Keep it private.\n"
            "  - Calm corner: a quiet space with simple breathing cards.\n"
            "  - Kindness moment: end the day by noticing one kind thing a classmate did.\n"
            "Class activity: read a short story about friendship and discuss how the characters felt.\n"
            "If you're worried about a student: follow your school's procedure and talk to the counselor.\n"
            "Remember: you are not expected to diagnose. Listen, stay calm, and refer on.\n"
            "Discussion prompt: what is one thing that helps you feel better on a hard day?"
        ),
        "principal": (
            "Goal: a school culture where students and staff feel supported.\n"
            "Plan:\n"
            "  - A short well-being routine in every class each morning.\n"
            "  - A clear, simple referral path so staff know who to talk to.\n"
            "  - A kindness or anti-bullying week each term.\n"
            "Staff well-being: protect planning time and check in on workload.\n"
            "What to check: anonymous student and staff surveys, reviewed as combined results.\n"
            "Families: share how the school supports well-being and who to contact with concerns."
        ),
        "superintendent": (
            "Goal: consistent well-being support across all schools.\n"
            "Checklist:\n"
            "  - Every school has access to counselors or support staff.\n"
            "  - Referral and safeguarding procedures are clear and up to date.\n"
            "  - Staff have basic well-being training.\n"
            "Privacy: well-being information is sensitive. Reports use combined, anonymous data only.\n"
            "Fairness check: compare access to counselors and support across schools.\n"
            "Board update: survey trends, support available, and gaps to close."
        ),
    },
}
