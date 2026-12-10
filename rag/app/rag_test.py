from service import answer_question

RAG_TEST_QUESTIONS = [
    {
        "law": "ÁFA",
        "question": "Milyen alapvető feltételek mellett hozhatnak létre adóalanyok csoportos adóalanyiságot?",
    },
    {
        "law": "ÁFA",
        "question": "Mi történik a tagok egymás közötti kapcsolataiban, és miben különbözik ettől a harmadik felekkel fennálló kapcsolatuk?",
    },
    {
        "law": "ÁFA",
        "question": "Mi szükséges ahhoz, hogy a csoportos adóalanyiság létrejöjjön?",
    },
    {
        "law": "ÁFA",
        "question": "Kérelmezheti-e a csoportos adóalanyiságot az az adóalany, aki már másik csoport tagja?",
    },
    {
        "law": "ÁFA",
        "question": "Mi történik, ha a csoport képviselője megszűnik ebben a minőségében, és 15 napon belül nem jelölnek ki új képviselőt?",
    },
    {
        "law": "ÁFA",
        "question": "Milyen felelősség terheli a csoport tagjait a csoport kötelezettségeiért?",
    },
    {
        "law": "ÁFA",
        "question": "Hogyan csatlakozhat egy kívül maradó vagy egy újonnan létrejött jogosult adóalany a már működő csoporthoz?",
    },
    {
        "law": "ÁFA",
        "question": "Ha a csatlakozási kérelemben konkrét időpontot jelölnek meg, mikor jöhet létre legkorábban a csatlakozás?",
    },
    {
        "law": "ÁFA",
        "question": "Milyen feltételekkel válhat ki egy tag a csoportos adóalanyiságból?",
    },
    {
        "law": "ÁFA",
        "question": "Mi történik a csoportos adóalanyisággal, ha valamelyik tagra már nem teljesülnek a csoport létrehozásához szükséges alapfeltételek?",
    },

    {
        "law": "SZJA",
        "question": "Mikor kell megszerzettnek tekinteni az ingatlan átruházásából származó jövedelmet?",
    },
    {
        "law": "SZJA",
        "question": "Miben tér el az ingatlan-nyilvántartásba bejegyzésre nem kötelezett vagyoni értékű jog átruházásából származó jövedelem megszerzésének időpontja az ingatlan átruházásáétól?",
    },
    {
        "law": "SZJA",
        "question": "Örökléssel megszerzett ingatlan esetén mely nap számít a szerzés időpontjának?",
    },
    {
        "law": "SZJA",
        "question": "Mi minősülhet ingatlan vagy vagyoni értékű jog átruházásából származó bevételnek?",
    },
    {
        "law": "SZJA",
        "question": "A kapott ellenérték minden része az ingatlanátruházásból származó bevétel részének számít?",
    },
    {
        "law": "SZJA",
        "question": "Milyen fő igazolt költségeket lehet levonni az ingatlan vagy vagyoni értékű jog átruházásából származó bevételből?",
    },
    {
        "law": "SZJA",
        "question": "Hogyan kell meghatározni a számított összeget, ha a megszerzésre fordított összeg a törvényben meghatározott módon nem állapítható meg?",
    },
    {
        "law": "SZJA",
        "question": "A szerzés óta eltelt idő függvényében a számított összeg mekkora része minősül jövedelemnek?",
    },
    {
        "law": "SZJA",
        "question": "Egy magánszemély 2022-ben 40 millió forintért vásárolt egy ingatlant, 5 millió forint igazolt értéknövelő beruházást végzett rajta, majd 2025-ben 70 millió forintért eladta, és az értékesítéssel kapcsolatban 1 millió forint igazolt költsége volt. Feltételezve, hogy ezek a költségek levonhatók és korábban nem számolta el őket, mekkora a számított összeg és ebből mennyi minősül jövedelemnek?",
    },
    {
        "law": "SZJA",
        "question": "Kell-e jövedelmet megállapítani, ha az ingatlan átruházásából megszerzett teljes bevételt az adózó a törvényben meghatározott adósságrendezési eljárás alapján teljes egészében tartozásai megfizetésére fordítja?",
    },
]


def run_rag_tests(limit: int | None = None) -> dict:
    selected_questions = (
        RAG_TEST_QUESTIONS[:limit]
        if limit is not None
        else RAG_TEST_QUESTIONS
    )

    results = []

    print("\n" + "#" * 120)
    print("RAG TRIAD TESZTFUTTATÁS INDUL")
    print(f"Tesztkérdések száma: {len(selected_questions)}")
    print("#" * 120)

    for i, test_case in enumerate(selected_questions, start=1):
        print("\n" + "#" * 120)
        print(f"TESZT {i}/{len(selected_questions)} | {test_case['law']}")
        print("#" * 120)

        result = answer_question(
            question=test_case["question"],
            debug=True,
        )

        results.append(
            {
                "law": test_case["law"],
                "question": test_case["question"],
                "answer": result["answer"],
            }
        )

    print("\n" + "#" * 120)
    print("RAG TRIAD TESZTFUTTATÁS VÉGE")
    print("#" * 120)

    return {
        "status": "completed",
        "test_count": len(selected_questions),
        "results": results,
    }