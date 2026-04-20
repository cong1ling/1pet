from typing import Dict, Optional

# 语言配置文件
LANGUAGES: Dict[str, Dict[str, str]] = {
    "en": {
        # 通用文本
        "Owner": "Owner",
        "Species": "Species",
        "Rarity": "Rarity",
        "Shiny": "Shiny",
        "Accessory": "Accessory",
        "Mood": "Mood",
        "mood_label": "Mood",
        "Check-in Streak": "Check-in Streak",
        "Hunger": "Hunger",
        "Happiness": "Happiness",
        "Level": "Level",
        "Affection": "Affection",
        "Trust": "Trust",
        "Curiosity": "Curiosity",
        "Energy": "Energy",
        "Social": "Social",
        "yes": "yes",
        "no": "no",
        
        # CLI 文本
        "no_pet_found": "No pet found. Run `1pet hatch` first.",
        "auto_hatching": "No pet found. Auto-hatching your buddy.",
        "buddy_online": "{name} is online. Type commands directly or `help` to see options.",
        "buddy_overview_title": "Buddy Overview",
        "buddy_summary": "Mood: {mood} | Hunger: {hunger} | Happiness: {happiness}",
        "buddy_llm_on": "LLM ready: {model}",
        "buddy_llm_off": "LLM offline. Run `llm-status` if this looks wrong.",
        "buddy_suggest_label": "Suggested next actions:",
        "buddy_tip_feed_now": "Feed immediately: `feed fish` or `feed snack`.",
        "buddy_tip_feed": "Top up hunger with `feed snack`.",
        "buddy_tip_play_soft": "Mood is low. Try `play zen` or `play nap`.",
        "buddy_tip_play": "Energy is okay. Try `play puzzle` or `play chaos`.",
        "buddy_tip_watch": "Use `watch` to inspect the current idle mood.",
        "buddy_tip_talk_llm": "Talk to your pet with `talk 你现在怎么样？`.",
        "buddy_tip_llm_status": "Check AI config with `llm-status`.",
        "buddy_tip_dress": "Try a cosmetic change with `dress crown`.",
        "buddy_project_summary": "Project: {repo} | Branch: {branch} | Dirty files: {dirty}",
        "buddy_project_commit": "Latest: {short_hash} {subject}",
        "buddy_quick_actions_label": "Quick actions:",
        "buddy_quick_actions_hint": "Tip: type `1`-`4` or the letter key shown in brackets to run them directly.",
        "buddy_shortcut_feed_now": "Feed now",
        "buddy_shortcut_feed": "Top up food",
        "buddy_shortcut_status": "Check status",
        "buddy_shortcut_talk": "Talk to pet",
        "buddy_shortcut_llm": "Check AI",
        "buddy_shortcut_play_soft": "Play softly",
        "buddy_shortcut_play": "Play a puzzle",
        "buddy_shortcut_watch": "Watch idle",
        "buddy_shortcut_project": "Review project",
        "buddy_shortcut_dress": "Dress up",
        "buddy_shortcut_help": "Open help",
        "buddy_running_shortcut": "Running shortcut {index}: {command}",
        "buddy_shell_closed": "Buddy shell closed.",
        "parse_error": "Parse error: {exc}",
        "see_you_next_time": "See you next time.",
        "unknown_command": "Unknown buddy command: {command}",
        "invalid_value": "Invalid value: {exc}",
        "pet_exists": "A pet already exists. Use `1pet hatch --reroll` to reroll it.",
        "hatch_complete": "{name} joined you as a {rarity} {species}.",
        "hatch_title": "Hatch Complete",
        "feed_message": "{name} munched on {food}. Hunger {hunger}, happiness {happiness}.",
        "feed_reaction_title": "{name}'s Food Review",
        "play_message": "{name} enjoyed {activity}. {stat} +{gain}.",
        "play_reaction_title": "{name}'s Play Review",
        "unknown_activity": "Unknown activity: {activity}. Choose from {options}.",
        "llm_unavailable": "LLM unavailable: {exc}",
        "llm_status_title": "LLM Status",
        "talk_effects_title": "State Changes",
        "talk_effects_none": "No visible state changes from this chat.",
        "talk_mood_shift": "Mood: {before} -> {after}",
        "already_checked_in": "{name} already checked in today. Current streak: {streak}.",
        "checkin_message": "{name} checked in for {date}. Streak {streak}, {stat} +2.",
        "checkin_title": "Daily Check-in",
        "git_inspect_failed": "Git inspect failed: {exc}",
        "repeated_commit": "No extra reward this time. I already judged this commit.",
        "commit_reward": "DEBUGGING +2, happiness +5.",
        "latest_commit_title": "Latest Commit",
        "pet_reacts_title": "{name} reacts",
        "project_status_title": "Project Status",
        "project_review_title": "{name} reviews the project",
        "project_repo_line": "Repo: {repo} | Branch: {branch}",
        "project_dirty_line": "Staged {staged}, unstaged {unstaged}, untracked {untracked}",
        "project_commit_line": "Latest: {short_hash} by {author} | {subject}",
        "project_reward_clean": "Repository is tidy. Happiness +2, DEBUGGING +1.",
        "project_reward_dirty": "There is still work on the floor. Hunger +1, DEBUGGING +1.",
        "unknown_accessory": "Unknown accessory: {accessory}. Choose from {options}.",
        "dress_message": "{name} is now wearing {accessory}.",
        "dress_reaction_title": "{name}'s Outfit Review",
        "recent_memories_title": "Recent Memories",
        "buddy_commands_title": "Buddy Commands",
        "shiny_pet_title": "Shiny Pet",
        "status_suffix": "'s Status",
        "rename_message": "{old_name} is now known as {new_name}.",
        "rename_help": "Rename your pet.",
        "rename_name_help": "New name for your pet.",
        
        # 命令帮助文本
        "app_help": "Raise a tiny terminal pet.",
        "hatch_help": "Hatch a new pet or reroll the current one.",
        "hatch_reroll_help": "Advance the reroll counter and hatch a new stable pet.",
        "hatch_seed_help": "Override the base seed on first hatch.",
        "hatch_animation_help": "Play a short hatch animation.",
        "status_help": "Show the current pet and its stats.",
        "feed_help": "Feed your pet to reduce hunger and raise happiness.",
        "feed_food_help": "What to feed your pet.",
        "play_help": "Play with your pet to improve stats.",
        "play_activity_help": "Play style: chaos, puzzle, nap, roast, or zen.",
        "talk_help": "Let your pet talk back.",
        "talk_message_help": "Optional message or question for your pet.",
        "talk_llm_help": "Use configured LLM mode when available.",
        "llm_status_help": "Show whether LLM mode is configured.",
        "checkin_help": "Daily check-in for streak rewards.",
        "react_help": "Let your pet react to the latest git commit.",
        "react_repo_help": "Git repository path to inspect.",
        "watch_help": "Watch the idle animation loop.",
        "watch_cycles_help": "Number of animation cycles.",
        "watch_speed_help": "Seconds per frame.",
        "dress_help": "Equip a cosmetic accessory.",
        "dress_accessory_help": "Accessory: none, cap, crown, leaf, headphones.",
        "buddy_help_command": "Launch the interactive buddy shell.",
        "main_help": "1pet terminal companion.",
        
        # 状态和情绪
        "mood_starving": "starving",
        "mood_grumpy": "grumpy",
        "mood_restless": "restless",
        "mood_calm": "calm",
        "mood_content": "content",
        "mood_ecstatic": "ecstatic",
        
        # 统计名称
        "stat_chaos": "CHAOS",
        "stat_snark": "SNARK",
        "stat_debugging": "DEBUGGING",
        "stat_wisdom": "WISDOM",
        "stat_patience": "PATIENCE",
        
        # 稀有度
        "rarity_common": "普通",
        "rarity_uncommon": "稀有",
        "rarity_rare": "稀有",
        "rarity_epic": "史诗",
        "rarity_legendary": "传说",
        
        # 配件
        "accessory_none": "none",
        "accessory_cap": "cap",
        "accessory_crown": "crown",
        "accessory_leaf": "leaf",
        "accessory_headphones": "headphones",
        
        # 物种
        "species_duck": "duck",
        "species_goose": "goose",
        "species_cat": "cat",
        "species_rabbit": "rabbit",
        "species_owl": "owl",
        "species_penguin": "penguin",
        "species_turtle": "turtle",
        "species_snail": "snail",
        "species_dragon": "dragon",
        "species_octopus": "octopus",
        "species_axolotl": "axolotl",
        "species_ghost": "ghost",
        "species_robot": "robot",
        "species_blob": "blob",
        "species_cactus": "cactus",
        "species_mushroom": "mushroom",
        "species_chonk": "chonk",
        "species_capybara": "capybara",
    },
    "zh": {
        # 通用文本
        "Owner": "主人",
        "Species": "物种",
        "Rarity": "稀有度",
        "Shiny": "闪光",
        "Accessory": "配件",
        "Mood": "心情",
        "mood_label": "心情",
        "Check-in Streak": "连续签到",
        "Hunger": "饥饿",
        "Happiness": "快乐",
        "Level": "等级",
        "Affection": "亲密度",
        "Trust": "信任度",
        "Curiosity": "好奇心",
        "Energy": "能量",
        "Social": "社交",
        "yes": "是",
        "no": "否",
        
        # CLI 文本
        "no_pet_found": "未找到宠物。请先运行 `1pet hatch` 孵化一个。",
        "auto_hatching": "未找到宠物。正在自动孵化你的伙伴。",
        "buddy_online": "{name} 已上线。直接输入命令或输入 `help` 查看选项。",
        "buddy_overview_title": "伙伴概览",
        "buddy_summary": "心情：{mood} | 饥饿：{hunger} | 快乐：{happiness}",
        "buddy_llm_on": "LLM 已就绪：{model}",
        "buddy_llm_off": "LLM 当前离线；如果这不对，运行 `llm-status` 检查。",
        "buddy_suggest_label": "建议下一步：",
        "buddy_tip_feed_now": "先喂食：`feed fish` 或 `feed snack`。",
        "buddy_tip_feed": "补一点状态：`feed snack`。",
        "buddy_tip_play_soft": "心情偏低，适合 `play zen` 或 `play nap`。",
        "buddy_tip_play": "状态还行，可以试试 `play puzzle` 或 `play chaos`。",
        "buddy_tip_watch": "用 `watch` 看看它现在的 idle 状态。",
        "buddy_tip_talk_llm": "可以直接 `talk 你现在怎么样？` 和它聊聊。",
        "buddy_tip_llm_status": "先用 `llm-status` 看看 AI 是否在线。",
        "buddy_tip_dress": "想换换观感可以试试 `dress crown`。",
        "buddy_project_summary": "项目：{repo} | 分支：{branch} | 脏文件：{dirty}",
        "buddy_project_commit": "最新提交：{short_hash} {subject}",
        "buddy_quick_actions_label": "快捷操作：",
        "buddy_quick_actions_hint": "提示：直接输入 `1`-`4`，或输入方括号里的字母键，就能执行。",
        "buddy_shortcut_feed_now": "立刻喂食",
        "buddy_shortcut_feed": "补点食物",
        "buddy_shortcut_status": "查看状态",
        "buddy_shortcut_talk": "和它聊天",
        "buddy_shortcut_llm": "检查 AI",
        "buddy_shortcut_play_soft": "轻松玩耍",
        "buddy_shortcut_play": "解谜玩耍",
        "buddy_shortcut_watch": "观看待机",
        "buddy_shortcut_project": "点评项目",
        "buddy_shortcut_dress": "换个装扮",
        "buddy_shortcut_help": "打开帮助",
        "buddy_running_shortcut": "正在执行快捷操作 {index}：{command}",
        "buddy_shell_closed": "伙伴 shell 已关闭。",
        "parse_error": "解析错误：{exc}",
        "see_you_next_time": "下次见。",
        "unknown_command": "未知命令：{command}",
        "invalid_value": "无效值：{exc}",
        "pet_exists": "宠物已存在。使用 `1pet hatch --reroll` 重新孵化。",
        "hatch_complete": "{name} 以 {rarity} {species} 的身份加入了你。",
        "hatch_title": "孵化完成",
        "feed_message": "{name} 享用了 {food}。饥饿值 {hunger}，快乐值 {happiness}。",
        "feed_reaction_title": "{name} 的食物点评",
        "play_message": "{name} 享受了 {activity}。{stat} +{gain}。",
        "play_reaction_title": "{name} 的玩耍感想",
        "unknown_activity": "未知活动：{activity}。请从 {options} 中选择。",
        "llm_unavailable": "LLM 不可用：{exc}",
        "llm_status_title": "LLM 状态",
        "talk_effects_title": "即时状态变化",
        "talk_effects_none": "这次聊天没有产生明显状态变化。",
        "talk_mood_shift": "心情：{before} -> {after}",
        "already_checked_in": "{name} 今天已经签到过了。当前连续签到：{streak}。",
        "checkin_message": "{name} 于 {date} 签到。连续签到 {streak}，{stat} +2。",
        "checkin_title": "每日签到",
        "git_inspect_failed": "Git 检查失败：{exc}",
        "repeated_commit": "这次没有额外奖励。我已经评价过这个提交了。",
        "commit_reward": "DEBUGGING +2，快乐值 +5。",
        "latest_commit_title": "最新提交",
        "pet_reacts_title": "{name} 的反应",
        "project_status_title": "项目状态",
        "project_review_title": "{name} 的项目点评",
        "project_repo_line": "仓库：{repo} | 分支：{branch}",
        "project_dirty_line": "已暂存 {staged}，未暂存 {unstaged}，未跟踪 {untracked}",
        "project_commit_line": "最新：{short_hash} by {author} | {subject}",
        "project_reward_clean": "仓库很整洁。快乐值 +2，调试 +1。",
        "project_reward_dirty": "地上还有改动没收干净。饥饿值 +1，调试 +1。",
        "unknown_accessory": "未知配件：{accessory}。请从 {options} 中选择。",
        "dress_message": "{name} 现在戴着 {accessory}。",
        "dress_reaction_title": "{name} 的换装点评",
        "recent_memories_title": "最近记忆",
        "buddy_commands_title": "伙伴命令",
        "shiny_pet_title": "闪光宠物",
        "status_suffix": "的状态",
        "rename_message": "{old_name} 已改名为 {new_name}。",
        "rename_help": "给你的宠物取个新名字。",
        "rename_name_help": "宠物的新名字。",
        
        # 命令帮助文本
        "app_help": "养育一只小小的终端宠物。",
        "hatch_help": "孵化一只新宠物或重新孵化当前宠物。",
        "hatch_reroll_help": "推进重新孵化计数器并孵化一只新的稳定宠物。",
        "hatch_seed_help": "在首次孵化时覆盖基础种子。",
        "hatch_animation_help": "播放简短的孵化动画。",
        "status_help": "显示当前宠物及其状态。",
        "feed_help": "喂食宠物以减少饥饿并增加快乐。",
        "feed_food_help": "喂给宠物的食物。",
        "play_help": "与宠物玩耍以提升属性。",
        "play_activity_help": "玩耍风格：chaos（混乱）、puzzle（解谜）、nap（打盹）、roast（吐槽）或 zen（禅）。",
        "talk_help": "让你的宠物回应你。",
        "talk_message_help": "给宠物的消息或问题（可选）。",
        "talk_llm_help": "在可用时使用配置的 LLM 模式。",
        "llm_status_help": "显示 LLM 模式是否已配置。",
        "checkin_help": "每日签到以获得连续奖励。",
        "react_help": "让你的宠物对最新的 git 提交做出反应。",
        "react_repo_help": "要检查的 Git 仓库路径。",
        "watch_help": "观看宠物的 idle 动画循环。",
        "watch_cycles_help": "动画循环次数。",
        "watch_speed_help": "每帧秒数。",
        "dress_help": "装备一个装饰性配件。",
        "dress_accessory_help": "配件：none（无）、cap（帽子）、crown（皇冠）、leaf（叶子）、headphones（耳机）。",
        "buddy_help_command": "启动交互式伙伴 shell。",
        "main_help": "1pet 终端伙伴。",
        
        # 状态和情绪
        "mood_starving": "饥饿",
        "mood_grumpy": "暴躁",
        "mood_restless": "不安",
        "mood_calm": "平静",
        "mood_content": "满足",
        "mood_ecstatic": "狂喜",
        
        # 统计名称
        "stat_chaos": "混乱",
        "stat_snark": "毒舌",
        "stat_debugging": "调试",
        "stat_wisdom": "智慧",
        "stat_patience": "耐心",
        
        # 稀有度
        "rarity_common": "普通",
        "rarity_uncommon": "稀有",
        "rarity_rare": "稀有",
        "rarity_epic": "史诗",
        "rarity_legendary": "传说",
        
        # 配件
        "accessory_none": "无",
        "accessory_cap": "帽子",
        "accessory_crown": "皇冠",
        "accessory_leaf": "叶子",
        "accessory_headphones": "耳机",
        
        # 物种
        "species_duck": "鸭子",
        "species_goose": "鹅",
        "species_cat": "猫",
        "species_rabbit": "兔子",
        "species_owl": "猫头鹰",
        "species_penguin": "企鹅",
        "species_turtle": "乌龟",
        "species_snail": "蜗牛",
        "species_dragon": "龙",
        "species_octopus": "章鱼",
        "species_axolotl": "蝾螈",
        "species_ghost": "幽灵",
        "species_robot": "机器人",
        "species_blob": " blob",
        "species_cactus": "仙人掌",
        "species_mushroom": "蘑菇",
        "species_chonk": " chonk",
        "species_capybara": "水豚",
    }
}

# 检测系统语言
import locale
import os

def get_system_language() -> str:
    """获取系统语言"""
    # 首先检查环境变量
    for env_var in ['LANG', 'LC_ALL', 'LANGUAGE']:
        lang = os.environ.get(env_var, '')
        if lang:
            return lang.split('_')[0].lower()

    # 在 Windows 上检查系统语言
    if os.name == 'nt':
        try:
            import ctypes
            windll = ctypes.windll
            lang_id = windll.kernel32.GetUserDefaultUILanguage()
            if lang_id in (2052, 3076, 4100):
                return "zh"
            elif lang_id in (1033, 2057, 3081, 4105, 5127, 6143, 8191):
                return "en"
        except Exception:
            pass

    try:
        lang, _ = locale.getlocale()
        if lang:
            return lang.split('_')[0].lower()
    except Exception:
        pass

    return "en"

# 全局语言设置
_current_language: Optional[str] = None

def set_language(lang: str) -> None:
    """设置当前语言"""
    global _current_language
    if lang in LANGUAGES:
        _current_language = lang
    else:
        _current_language = "en"

def get_language() -> str:
    """获取当前语言"""
    global _current_language
    if _current_language is None:
        _current_language = get_system_language()
    return _current_language

def _(key: str, **kwargs) -> str:
    """获取翻译文本"""
    lang = get_language()
    translations = LANGUAGES.get(lang, LANGUAGES["en"])
    text = translations.get(key, LANGUAGES["en"].get(key, key))
    if kwargs:
        return text.format(**kwargs)
    return text
