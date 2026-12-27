// Labels and tabulated measurements shared by the paper and interactive views.
const paperData = (() => {
  const gpt = ["GPT-6 Astra","GPT-5.6 Sol","GPT-5.5","GPT-5.4","GPT-5.3 Codex","GPT-5.2"];
  const claude = ["Claude Opus 5.5","Claude Opus 5","Claude Opus 4.8","Claude Opus 4.7","Claude Opus 4.6","Claude Opus 4.5"];
  const others = ["Kimi K3","GLM 5.3","MiniMax M3","MiniMax M2.5","DeepSeek V4 Pro","Gemini 3.8 Flash","Qwen 3.8 Flash"];
  const tasks = [["Creative Writing", "EQ-Bench"], ["Longform Writing", "EQ-Bench"],
    ["PersonalityBench", "Artificial Analysis"], ["MMMU-Pro", "Artificial Analysis"], ["Vision", "LMArena"]];
  const domainNames = ["Student Essay","Peer Review","Legal","Medical","Personal Life","Career","Creative Writing","Finance","Technology","General"];
  const ratios = [9.8, 13.9, 9.5];
  const groups = [
    {
      name: "Thinking in Creative Writing", before: "Non-thinking", after: "Thinking",
      models: ["Qwen 3.5 2B","Qwen 3.5 4B","Qwen 3.5 9B","Qwen 3.5 27B","Gemma 4 12B","Gemma 4 26B A4B","Gemma 4 31B"],
      initial: 1
    },
    {
      name: "Agent harnesses across ten domains", before: "Direct API", after: "Harness",
      models: ["Claude Sonnet 5.5 <small>Claude Code</small>","GPT-6.1 Sol <small>Codex CLI</small>","GLM-5.3 <small>ZCode</small>"],
      initial: 0
    },
    {
      name: "Post-training across ten domains", before: "Base", after: "Post-training",
      models: ["OLMo 3 7B Instruct","OLMo 3 7B Think","OLMo 3 32B Think","Qwen 2.5 7B Instruct",
        "Qwen 2.5 Coder 7B Instruct","Qwen 2.5 VL 7B Instruct","Qwen 2.5 32B Instruct",
        "Qwen 2.5 Coder 32B Instruct","Qwen 2.5 VL 32B Instruct"],
      initial: 2
    }
  ];
  // Appendix tables 24 and 21. Rows within each level are GPT then Claude.
  // Counts give [before, after, newly selected, no longer selected].
  const counts = [
    [[3326,4996,2576,906],[3326,5238,2895,983],[3326,8504,6958,1780],
     [3497,3582,748,663],[3497,3528,1343,1312],[3497,3820,1859,1536]],
    [[183,186,160,157],[183,264,227,146],[183,255,244,172],
     [66,58,37,45],[66,39,28,55],[66,16,8,58]],
    [[32,15,8,25],[32,3,3,32],[32,2,2,32],[67,57,23,33],[67,15,15,67],[67,0,0,67]]
  ];
  // Original and three style instructions for each model, in [AMW, MMD] pairs.
  const distances = [
    [5.157,.4472,13.527,.5461,21.251,.5601],[5.321,.4545,11.655,.4963,12.787,.4864],
    [6.682,.5276,15.226,.5856,6.799,.3291],[6.347,.5122,10.021,.4553,4.730,.2769],
    [4.583,.4202,5.792,.3099,32.682,.6101],[4.608,.4205,5.206,.2819,14.846,.3188],
    [3.866,.3704,3.578,.1972,2.431,.0804],[3.960,.3765,3.241,.1779,1.856,.0538]
  ];
  const format = n => n.toLocaleString("en-US");
  const models = ["GPT-5.6 Sol", "Claude Opus 5"];
  const methods = ["ODP", "Humanizer", "StopSlop"];
  return {gpt, claude, others, tasks, domainNames, ratios, groups, counts, distances, format, models, methods};
})();
