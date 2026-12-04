# Meantime — GPTScan: Detecting Logic Vulnerabilities in Smart Contracts by Combining GPT with Program Analysis

**Maya:** Welcome back to Meantime. I’m Maya. You’re probably squeezing in a workout or a commute right now, so we’re going to get straight to the point. Today, we’re looking at a paper that could save your portfolio from a logic bomb. The paper is titled 'GPTScan: Detecting Logic Vulnerabilities in Smart Contracts by Combining GPT with Program Analysis.' Alex, what’s the core problem here that we’re trying to solve?

**Alex:** Thanks, Maya. The core problem is that smart contracts—those self-executing programs on the blockchain—are incredibly dangerous right now. We’re talking about billions of dollars in losses. The issue is that most existing security tools, like Slither, are great at finding simple bugs, like integer overflow or re-entrancy. But a recent study found that about 80 percent of the real-world bugs in Web3 aren’t these simple patterns. They are logic bugs. They live in the business logic, the specific rules of how money moves. And those are incredibly hard for traditional tools to find because they don't understand the meaning of the code, only the structure.

**Maya:** So, logic bugs are the silent killers. And you mentioned GPT. Why not just ask GPT to audit the code for us? Why do we need a new system?

**Alex:** That’s a great question. You might think, 'Hey, GPT understands code, let’s just ask it.' But if you do that, you get garbage. Previous attempts to just ask GPT to find vulnerabilities resulted in false positives—warnings that turn out to be harmless—up to 96 percent of the time. GPT is too random. It hallucinates. It doesn’t know the context. So, the key idea here isn't to replace the auditor with GPT, but to use GPT as a super-powered filter to narrow down the suspects, and then use traditional static analysis to confirm the crime. Think of it like this: imagine a massive warehouse full of boxes. Static analysis is a guard who walks the perimeter and checks for broken windows. GPT is a security guard who knows the specific thief's routine. But GPT is too vague. So, you hire GPT to point out exactly which aisle the thief is likely in, and then you use the perimeter guard’s checklist to confirm if the thief is actually there. That’s GPTScan. It uses GPT to understand the logic, and static analysis to verify the mechanics.

**Maya:** Okay, I can visualize that. Let's build the architecture in my head. Where does the code go first?

**Alex:** Picture the pipeline starting with the project folder. The first stage is a massive filter. A smart contract project isn't just one file; it’s often dozens or even hundreds of files. The authors first strip out the junk. They remove test files, node_modules, and third-party libraries. But here’s the tricky part: developers often copy-paste code from OpenZeppelin, a famous security library. If you scan that code, you’ll get false positives. So, the system has a whitelist of OpenZeppelin function signatures. If a function matches that signature exactly, it’s considered safe and filtered out immediately. What’s left is the core business logic of the project.

**Maya:** So we’ve got the core files. What’s the next step?

**Alex:** Next, we move to function-level filtering. Not every function in the core code is a suspect. The authors use a YAML-based rule set to filter functions based on keywords and content. For example, if we're looking for a 'Risky First Deposit' bug, we look for functions that contain combinations of words like 'total', 'supply', and 'liquidity'. If a function doesn't match these keywords, it’s skipped. This is crucial because it saves us from feeding useless code to GPT, which saves money and time. After this, we run a reachability analysis. We build a call graph to see who can call whom. If a function is private and can only be called by itself, it’s not a security risk. We only keep functions that are reachable by a potential attacker.

**Maya:** Okay, we’ve narrowed it down to a few suspect functions. Now we bring in GPT. How does GPT actually do the matching?

**Alex:** This is where the paper gets clever. Instead of giving GPT a high-level description like 'Find a price manipulation bug,' they break the vulnerability down into two parts: a Scenario and a Property. A Scenario describes what the function *does*. For instance, 'This function mints tokens or adds liquidity.' A Property describes the specific condition that makes it vulnerable. For the same bug, the property might be 'and it does this when the total supply is zero.' The authors created ten common logic vulnerabilities and manually broke them down into these code-level scenarios and properties. They then feed the candidate function to GPT and ask a series of Yes-or-No questions. First, does it match the scenario? Then, does it match the property? If the answer is yes to both, the function is flagged as a potential match.

**Maya:** GPT is still going to be a bit noisy, right? How do they handle that randomness?

**Alex:** Exactly. GPT is naturally random. If you ask the same question twice, you might get different answers. To fix this, the authors used a prompt engineering trick called 'mimic in the background.' They instruct GPT to pretend it is answering the question in the background five times. It writes down the answer five times, and then it provides the most frequently appearing answer as the final result. This forces the model to be consistent and reduces the chance of a random hallucination throwing off the detection.

**Maya:** So GPT gives us a list of suspects. But we can't trust GPT blindly. That's where the static analysis comes back in. How does that confirmation work?

**Alex:** Right. Once GPT flags a function, we need to prove it. GPT is good at understanding *what* the code is doing, but it might miss the specific variable names or the order of statements. So, the system asks GPT to point out the specific variables or statements involved in the vulnerability. For example, in a 'Risky First Deposit' bug, GPT might identify that the variable `_pool` holds the total supply and `_shares` holds the deposit amount. Once we have those specific variables and statements, we pass them to specialized static analysis modules. The authors implemented four types of static checks to verify the logic. First is Data Flow Tracing, which checks if the variables actually depend on each other. Second is Value Comparison Check, which looks for `require` or `assert` statements that compare variables. Third is Order Check, which verifies that statements are executed in the correct sequence. And fourth is Function Argument Check, which ensures that sensitive arguments can be controlled by the user.

**Maya:** That sounds like a lot of moving parts. How did they test this? What were the results?

**Alex:** They tested it on three diverse datasets totaling 400 projects and 472,000 lines of code. The first dataset, called Top200, consisted of the top 200 market cap contracts. These are supposed to be safe. The results were impressive: a false positive rate of only 4.39 percent. That means if you scanned a million lines of code from these top projects, you’d only get about 44 false alarms. That’s very low. For token contracts in the DefiHacks dataset, precision was over 90 percent. For the larger, more complex projects in Web3Bugs, precision dropped to about 57 percent, but recall—the ability to find the real bugs—was still over 80 percent. So, it might flag a few false alarms in complex code, but it catches almost all the real vulnerabilities.

**Maya:** That’s a good trade-off. And what about the cost? Is this tool expensive to run?

**Alex:** It’s surprisingly cheap. They used the GPT-3.5 model, which is much cheaper than GPT-4. On average, it costs about 0.01 US dollars to scan a thousand lines of Solidity code. It takes about 14 seconds to scan that same amount. That’s incredibly fast and cost-effective compared to hiring a human auditor or using a cloud-based static analysis service.

**Maya:** Did they find anything that human auditors missed?

**Alex:** Yes, and that’s one of the coolest parts. GPTScan identified 9 new vulnerabilities in the Web3Bugs dataset that were not listed in the original audit reports. These were real bugs that the human auditors missed. Specifically, they found 5 'Risky First Deposit' bugs and 3 'Price Manipulation by AMM' bugs that had gone unnoticed. This shows that combining AI with static analysis can actually find gaps in human expertise.

**Maya:** What are the limitations? Nothing is perfect.

**Alex:** The main limitation is that it still struggles with very complex logic, particularly Price Manipulation by AMM. The authors found that GPTScan sometimes misses these because the logic is spread across multiple functions, and the static analysis tool they used lacks 'alias analysis'—the ability to know that two different variable names actually refer to the same thing. Also, it relies on the quality of the 'Scenario and Property' descriptions. If those aren't perfectly crafted, the matching won't be perfect. But overall, it’s a massive step forward for automated auditing.

**Maya:** So, to summarize, we have a system that uses GPT to understand the story of the code and static analysis to verify the facts. It’s fast, cheap, and it finds the bugs that traditional tools miss. Alex, what is the one thing a busy researcher should take away from this?

**Alex:** The takeaway is that you don't need to choose between AI and traditional analysis. You need to combine them. GPTScan proves that treating GPT as a code understanding tool, rather than a code generation tool, allows you to leverage its semantic understanding while keeping the precision of static analysis. It’s the best of both worlds for catching those elusive logic vulnerabilities.

**Maya:** Excellent. Thanks for breaking that down, Alex. Keep your eyes closed and enjoy the rest of your workout.

**Alex:** Thanks, Maya.
