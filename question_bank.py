# topic name (lowercase) -> list of (question, options, index of correct option)
QUESTION_BANK = {
    "photosynthesis": [
        ("Which pigment captures most light energy in plants?", ["Chlorophyll", "Haemoglobin", "Melanin"], 0),
        ("Where does the light reaction occur?", ["Thylakoid membrane", "Stroma", "Mitochondria"], 0),
        ("Which gas is released as a by-product?", ["Carbon dioxide", "Oxygen", "Nitrogen"], 1),
        ("Where does the Calvin cycle take place?", ["Stroma", "Nucleus", "Thylakoid lumen"], 0),
        ("What is the main sugar product of photosynthesis?", ["Sucrose", "Glucose", "Lactose"], 1),
    ],
    "newton's laws": [
        ("Which law is also called the law of inertia?", ["First law", "Second law", "Third law"], 0),
        ("Newton's second law is:", ["F = ma", "E = mc²", "V = IR"], 0),
        ("Action and reaction forces act on:", ["The same body", "Different bodies", "No body"], 1),
        ("The SI unit of force is the:", ["Joule", "Newton", "Watt"], 1),
        ("A 2 kg mass accelerates at 3 m/s². The net force is:", ["1.5 N", "5 N", "6 N"], 2),
    ],
    "binary trees": [
        ("Maximum children of a binary tree node?", ["1", "2", "3"], 1),
        ("In-order traversal visits nodes in the order:", ["Left, root, right", "Root, left, right", "Left, right, root"], 0),
        ("In a binary search tree the left child is:", ["Greater than the parent", "Smaller than the parent", "Equal to the parent"], 1),
        ("Height of a tree with a single node (edges counted):", ["0", "1", "2"], 0),
        ("Which traversal uses a queue?", ["Pre-order", "Level-order", "Post-order"], 1),
    ],
    "cell division": [
        ("Mitosis produces:", ["Two identical cells", "Four different cells", "One cell"], 0),
        ("Chromosomes line up at the centre during:", ["Prophase", "Metaphase", "Telophase"], 1),
        ("Meiosis produces cells that are:", ["Diploid", "Haploid", "Triploid"], 1),
        ("DNA replicates during which phase?", ["S phase", "M phase", "G0 phase"], 0),
        ("Crossing over occurs in:", ["Mitosis", "Meiosis I", "Cytokinesis"], 1),
    ],
    "atomic structure": [
        ("Which particle has a negative charge?", ["Proton", "Neutron", "Electron"], 2),
        ("The atomic number equals the number of:", ["Protons", "Neutrons", "Nucleons"], 0),
        ("Where are protons and neutrons found?", ["In the shells", "In the nucleus", "Between atoms"], 1),
        ("Isotopes of an element differ in their number of:", ["Protons", "Electrons", "Neutrons"], 2),
        ("Maximum electrons in the first shell?", ["2", "8", "18"], 0),
    ],
    "algebra basics": [
        ("Solve 2x + 6 = 14.", ["x = 4", "x = 7", "x = 10"], 0),
        ("Simplify 3a + 5a.", ["15a", "8a", "8a²"], 1),
        ("Expand 2(x + 3).", ["2x + 3", "x + 6", "2x + 6"], 2),
        ("If y = 3x and x = 5, then y is:", ["8", "15", "35"], 1),
        ("Factorise x² - 9.", ["(x - 3)(x + 3)", "(x - 9)(x + 1)", "(x - 3)²"], 0),
    ],
}

# subject name (lowercase) -> (topic, difficulty 1-3) added automatically with the subject
STARTER_TOPICS = {
    "biology": [("Photosynthesis", 3), ("Cell division", 1)],
    "physics": [("Newton's laws", 2)],
    "chemistry": [("Atomic structure", 2)],
    "computer science": [("Binary trees", 2)],
    "mathematics": [("Algebra basics", 2)],
}
STARTER_TOPICS["maths"] = STARTER_TOPICS["math"] = STARTER_TOPICS["mathematics"]
STARTER_TOPICS["cs"] = STARTER_TOPICS["computer science"]
