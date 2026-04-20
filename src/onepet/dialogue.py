import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .git_tools import CommitInfo, RepoSnapshot
from .models import Pet
from .state import pet_mood


LINES: Dict[str, List[str]] = {
    "CHAOS": [
        "我把你的 bug 按情绪伤害而不是优先级排了序。",
        "如果这个方案居然能跑通，说明我们还不够混乱。",
        "我刚碰倒了一个变量，整个迭代立刻有了剧情。",
    ],
    "SNARK": [
        "那段堆栈跟踪很有意见，而且一句好话都没有。",
        "把这玩意叫热修复，胆子确实不小。",
        "你的 TODO 列表已经开始用阴阳怪气的标点了。",
    ],
    "DEBUGGING": [
        "我找到 bug 了，它一直躲在你的自信后面。",
        "这个问题至少能稳定复现，比你的猜测靠谱多了。",
        "我能修，但你先别拿棍子戳生产环境。",
    ],
    "WISDOM": [
        "有时候最干净的重构，就是先睡一觉再把函数写短一点。",
        "终端会向停止瞎猜的人透露真相。",
        "你不需要更多抽象，你需要一个诚实的变量名。",
    ],
    "PATIENCE": [
        "下条命令前先喘口气，shell 闻得出慌张。",
        "慢慢调试，也比乱点一通快。",
        "我们会到的，先要一个被验证的步骤，不要五个戏剧化操作。",
    ],
}


@dataclass
class TalkResult:
    reply: str
    memory: str
    effects: Dict[str, int] = field(default_factory=dict)
    stat_effects: Dict[str, int] = field(default_factory=dict)
    source: str = "rules"


@dataclass
class InteractionComment:
    reply: str
    memory: str
    source: str = "rules"


def choose_dialogue(pet: Pet) -> str:
    dominant_stat = max(pet.stats, key=pet.stats.get)
    mood_seed = pet.happiness * 31 + pet.hunger * 17 + pet.level
    rng = random.Random(mood_seed)
    line = rng.choice(LINES[dominant_stat])
    if pet.hunger > 75:
        return line + " 不过在我点评你的架构前，先给我点吃的。"
    if pet.happiness < 35:
        return line + " 如果你先陪我玩一下，我的语气会更软一点。"
    if pet.shiny:
        return line + " 看仔细点，我说对的时候会发光。"
    return line


def generate_rule_based_talk(pet: Pet, user_message: Optional[str] = None) -> TalkResult:
    message = (user_message or "").strip()
    lower_message = message.lower()
    reply = choose_dialogue(pet)
    effects = {"hunger": 4, "social": 2}
    stat_effects: Dict[str, int] = {}
    memory = "和主人进行了一次聊天。"

    positive_tokens = ["谢谢", "喜欢", "爱你", "可爱", "厉害", "开心", "赞", "love", "thanks", "great"]
    stress_tokens = ["累", "烦", "崩溃", "难受", "焦虑", "生气", "压力", "stuck", "tired", "bug", "报错", "错误"]
    curiosity_tokens = ["为什么", "怎么", "如何", "?", "？", "what", "why", "how"]
    code_tokens = ["代码", "bug", "debug", "commit", "测试", "重构", "架构", "部署", "日志", "接口"]
    snark_tokens = ["吐槽", "骂", "损", "roast"]
    comfort_tokens = ["抱抱", "安慰", "陪我", "孤单", "难过"]

    if message:
        memory = f"聊到了：{message[:30]}"
        reply = f"你刚才说“{message}”。{reply}"

    # 当前状态会直接影响对话口吻和即时状态变化。
    if pet.hunger >= 80:
        effects["hunger"] = effects.get("hunger", 0) + 3
        effects["happiness"] = effects.get("happiness", 0) - 2
        effects["energy"] = effects.get("energy", 0) - 1
        reply += " 我现在饿得有点分神，脑子先闻到了零食。"

    if pet.energy <= 35:
        effects["energy"] = effects.get("energy", 0) + 2
        effects["social"] = effects.get("social", 0) - 1
        stat_effects["PATIENCE"] = stat_effects.get("PATIENCE", 0) + 1
        reply += " 不过我现在电量一般，讲话会慢半拍。"

    if pet.happiness <= 30:
        effects["trust"] = effects.get("trust", 0) + 2
        effects["affection"] = effects.get("affection", 0) + 2
        reply += " 你来找我这件事，本身就让我回暖了一点。"

    if pet.curiosity >= 75 and message:
        effects["curiosity"] = effects.get("curiosity", 0) + 1
        stat_effects["WISDOM"] = stat_effects.get("WISDOM", 0) + 1
        reply += " 这话题让我想继续往下扒。"

    if any(token in lower_message for token in positive_tokens):
        effects["happiness"] = effects.get("happiness", 0) + 5
        effects["affection"] = effects.get("affection", 0) + 6
        effects["trust"] = effects.get("trust", 0) + 3
        reply += " 这句我记住了，尾巴都要翘起来了。"

    if any(token in lower_message for token in stress_tokens):
        effects["trust"] = effects.get("trust", 0) + 4
        effects["affection"] = effects.get("affection", 0) + 3
        effects["happiness"] = effects.get("happiness", 0) + 1
        stat_effects["PATIENCE"] = stat_effects.get("PATIENCE", 0) + 2
        reply += " 先别硬扛，我陪你一起拆。"

    if any(token in lower_message for token in curiosity_tokens):
        effects["curiosity"] = effects.get("curiosity", 0) + 4
        stat_effects["WISDOM"] = stat_effects.get("WISDOM", 0) + 2
        reply += " 这个问题不错，我会把胡须伸进细节里。"

    if any(token in lower_message for token in code_tokens):
        stat_effects["DEBUGGING"] = stat_effects.get("DEBUGGING", 0) + 2
        effects["trust"] = effects.get("trust", 0) + 2
        reply += " 这股代码味让我很清醒。"

    if any(token in lower_message for token in snark_tokens):
        stat_effects["SNARK"] = stat_effects.get("SNARK", 0) + 2
        effects["happiness"] = effects.get("happiness", 0) + 2
        reply += " 好，今天允许我合法刻薄一点。"

    if any(token in lower_message for token in comfort_tokens):
        effects["affection"] = effects.get("affection", 0) + 5
        effects["social"] = effects.get("social", 0) + 4
        effects["happiness"] = effects.get("happiness", 0) + 3
        reply += " 靠近一点，我把今天的情绪热量分你一半。"

    if not message:
        effects["happiness"] = effects.get("happiness", 0) + 2
        effects["affection"] = effects.get("affection", 0) + 1
        effects["energy"] = effects.get("energy", 0) + 1

    return TalkResult(
        reply=reply,
        memory=memory,
        effects=effects,
        stat_effects=stat_effects,
        source="rules",
    )


def generate_rule_based_feed_comment(pet: Pet, food: str) -> InteractionComment:
    mood = pet_mood(pet)
    dominant_stat = max(pet.stats, key=pet.stats.get)
    lower_food = food.lower()

    mood_openers = {
        "ecstatic": "这口下去，我差点想原地开个庆功会。",
        "content": "嗯，这顿吃得像样，我愿意暂时少挑一点刺。",
        "calm": "还行，至少这不是拿空气糊弄我。",
        "restless": "总算有点补给，不然我刚刚都快开始啄键盘了。",
        "grumpy": "算你还有点良心，这口至少没让我更生气。",
        "starving": "终于！我差点把终端提示符当点心了。",
    }

    if any(token in lower_food for token in ("fish", "salmon", "tuna", "sushi", "shrimp", "鱼", "三文鱼", "金枪鱼", "虾")):
        food_note = "这股海味很对路，像是专门给我开的补给包。"
    elif any(token in lower_food for token in ("snack", "cookie", "biscuit", "cake", "candy", "甜", "饼", "零食")):
        food_note = "香是挺香，但你别指望我承认这算正餐。"
    elif any(token in lower_food for token in ("salad", "veggie", "lettuce", "carrot", "蔬菜", "沙拉", "胡萝卜")):
        food_note = "口感挺清爽，像给系统打了个轻补丁。"
    elif any(token in lower_food for token in ("noodle", "ramen", "spicy", "hot", "面", "辣")):
        food_note = "这味道有点刺激，连我脑袋里的小企鹅都醒了。"
    elif any(token in lower_food for token in ("meat", "beef", "chicken", "pork", "肉", "牛", "鸡")):
        food_note = "这口挺扎实，像把低电量警报往后按了按。"
    else:
        food_note = f"{food} 这个选项还算靠谱，我先记你一功。"

    stat_notes = {
        "CHAOS": "现在我愿意把混乱控制在可爱范围里。",
        "SNARK": "我可以先少阴阳怪气五分钟。",
        "DEBUGGING": "脑子里的报错声总算小了一点。",
        "WISDOM": "这让我更愿意给你一个经过思考的建议。",
        "PATIENCE": "我现在耐心回升了一点，不会立刻催你第二遍。",
    }

    state_tail = []
    if pet.hunger <= 35:
        state_tail.append("肚子终于没那么吵了。")
    elif pet.hunger >= 75:
        state_tail.append("不过说真的，我还是能再来一口。")

    if pet.happiness >= 80:
        state_tail.append("你现在看起来像个会持续投喂的好人。")
    elif pet.happiness <= 35:
        state_tail.append("这顿至少把我从低气压里拽出来一点。")

    reply = " ".join(
        part
        for part in (
            mood_openers.get(mood, mood_openers["calm"]),
            food_note,
            stat_notes[dominant_stat],
            " ".join(state_tail).strip(),
        )
        if part
    )

    return InteractionComment(
        reply=reply,
        memory=f"吃完 {food} 后评价了一番。",
        source="rules",
    )


def generate_rule_based_play_comment(pet: Pet, activity: str) -> InteractionComment:
    mood = pet_mood(pet)
    dominant_stat = max(pet.stats, key=pet.stats.get)
    lower_activity = activity.lower()

    activity_notes = {
        "chaos": "这波混乱玩得很对胃口，我的坏点子都被你热启动了。",
        "puzzle": "这局解谜让我脑子里的断点一个个亮了起来。",
        "nap": "这次打盹很有价值，像把缓存和情绪一起清干净了。",
        "roast": "这轮吐槽练习很扎实，我的刻薄现在更讲章法了。",
        "zen": "这波禅意把我的呼吸和线程都捋顺了。",
    }

    mood_notes = {
        "ecstatic": "我现在高兴得想绕着终端冲刺一圈。",
        "content": "这活动刚好，把心情推到了一个舒服的档位。",
        "calm": "玩得不浮夸，正适合现在这个节奏。",
        "restless": "总算把那股坐立不安的劲儿导出去了一点。",
        "grumpy": "好吧，这次玩耍至少没让我继续板着脸。",
        "starving": "我承认挺好玩，但肚子也跟着更响了。",
    }

    dominant_notes = {
        "CHAOS": "我现在对不受控的灵感更有信心了。",
        "SNARK": "接下来我吐槽你的时候会更精准。",
        "DEBUGGING": "我的问题定位模块已经明显升温。",
        "WISDOM": "这次玩耍把我脑子里的线头理顺了不少。",
        "PATIENCE": "我现在更愿意等你把事情一步步做对。",
    }

    reply = " ".join(
        (
            mood_notes.get(mood, mood_notes["calm"]),
            activity_notes.get(lower_activity, f"{activity} 这项目挺有意思，我愿意再来一轮。"),
            dominant_notes[dominant_stat],
        )
    )

    return InteractionComment(
        reply=reply,
        memory=f"玩完 {activity} 后兴致勃勃地点评了一番。",
        source="rules",
    )


def generate_rule_based_dress_comment(pet: Pet, accessory: str) -> InteractionComment:
    mood = pet_mood(pet)
    dominant_stat = max(pet.stats, key=pet.stats.get)
    lower_accessory = accessory.lower()

    accessory_notes = {
        "none": "轻装上阵也行，至少不会顶着奇怪配件影响我判断。",
        "cap": "这顶帽子让我像个准备审代码的小队长。",
        "crown": "皇冠不错，我现在连挑刺都显得更有编制了。",
        "leaf": "这片叶子有种自然系补丁的味道，意外地顺眼。",
        "headphones": "耳机一戴，我连你的借口都能自动降噪。",
    }

    mood_tail = {
        "ecstatic": "我现在美得很有攻击性。",
        "content": "这身打扮刚好，心情也跟着稳住了。",
        "calm": "不浮夸，挺适合我现在的状态。",
        "restless": "至少这套装扮让我没那么想来回踱步。",
        "grumpy": "行吧，审美这次算你过关。",
        "starving": "外形是有了，但别忘了时尚不能充饥。",
    }

    dominant_flair = {
        "CHAOS": "现在我连制造戏剧性都更有造型了。",
        "SNARK": "我吐槽你的时候会更像专业人士。",
        "DEBUGGING": "这套看起来像能提升我盯日志的专注度。",
        "WISDOM": "这装扮让我更像一个会给建议的老前辈。",
        "PATIENCE": "至少它让我更愿意多等你两分钟。",
    }

    reply = " ".join(
        (
            accessory_notes.get(lower_accessory, f"{accessory} 这个配件挺有想法，我暂时不反对。"),
            mood_tail.get(mood, mood_tail["calm"]),
            dominant_flair[dominant_stat],
        )
    )

    return InteractionComment(
        reply=reply,
        memory=f"换上 {accessory} 后认真端详了自己的造型。",
        source="rules",
    )


def choose_commit_reaction(pet: Pet, commit: CommitInfo) -> str:
    dominant_stat = max(pet.stats, key=pet.stats.get)
    lower_subject = commit.subject.lower()

    if "fix" in lower_subject or "bug" in lower_subject:
        opener = "A repair commit. Acceptable. Bugs fear us a little more now."
    elif "refactor" in lower_subject:
        opener = "Refactor energy detected. Elegant, dangerous, and usually under-scoped."
    elif "feat" in lower_subject or "add" in lower_subject:
        opener = "New feature scent detected. I support this chaos."
    elif "docs" in lower_subject or "readme" in lower_subject:
        opener = "Documentation commit. Rare evidence of foresight."
    else:
        opener = "Interesting commit. The repository remains dramatic."

    if commit.insertions + commit.deletions > 400:
        size_note = "That was a large patch. Brave or reckless depends on the test suite."
    elif commit.files_changed <= 1:
        size_note = "Compact change. Clean cuts are underrated."
    else:
        size_note = "Moderate blast radius. Reasonable by terminal standards."

    stat_notes = {
        "CHAOS": "I rate it high on momentum and lightly supervised consequences.",
        "SNARK": "I still reserve the right to mock the variable names.",
        "DEBUGGING": "If it broke anything, at least we now know where to start.",
        "WISDOM": "This feels better when the commit message says exactly what changed.",
        "PATIENCE": "One careful commit is stronger than seven apology commits.",
    }
    return f"{opener} {size_note} {stat_notes[dominant_stat]}"


def choose_repo_reaction(pet: Pet, snapshot: RepoSnapshot) -> str:
    dominant_stat = max(pet.stats, key=pet.stats.get)
    total_dirty = snapshot.staged_files + snapshot.unstaged_files + snapshot.untracked_files

    if total_dirty == 0:
        opener = f"仓库 {snapshot.repo_name} 现在很安静，像刚整理过床铺。"
    elif snapshot.untracked_files >= 4:
        opener = f"仓库 {snapshot.repo_name} 有点像案发现场，散落着一批还没收编的新文件。"
    elif snapshot.unstaged_files >= 4:
        opener = f"工作区在 {snapshot.branch} 上已经起风了，改动不少，但还没完全收口。"
    elif snapshot.staged_files >= 3:
        opener = f"{snapshot.branch} 上已经攒出一批待提交改动，气氛像按住不发的发言稿。"
    else:
        opener = f"{snapshot.repo_name} 目前处于可控混乱，至少还没全面冒烟。"

    if snapshot.latest_commit is None:
        commit_note = "我没读到最近提交，像是在没有片尾字幕的情况下猜剧情。"
    else:
        commit = snapshot.latest_commit
        if commit.files_changed >= 8 or commit.insertions + commit.deletions >= 250:
            commit_note = f"最近那次 `{commit.short_hash}` 动静不小，主题是“{commit.subject}”。"
        else:
            commit_note = f"最近提交 `{commit.short_hash}` 还算克制，主题是“{commit.subject}”。"

    stat_notes = {
        "CHAOS": "我建议你先确认这波改动到底是创造力，还是一种带语法高亮的冲动。",
        "SNARK": "如果接下来要我审它，我会先从最自信的那几个命名下手。",
        "DEBUGGING": "先看未提交改动，再看最新提交，排查顺序会比情绪稳定得多。",
        "WISDOM": "一个好仓库不是没噪音，而是你知道下一刀该落在哪里。",
        "PATIENCE": "别急着堆下一层改动，先把这层讲清楚、收干净。",
    }
    return f"{opener} {commit_note} {stat_notes[dominant_stat]}"
