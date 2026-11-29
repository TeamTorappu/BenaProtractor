#----------------------------------------
# 伤害类Node
#----------------------------------------
from dictionary import enum_dictionary
from analyzer import analyze_buff, analyze_damage, analyze_target_options, to_percent
    
# 造成伤害
def AdvancedApplyDamage(node,blackboard):
    # 未解析参数：_emitSourceOnCalculateDamage
    source_name = enum_dictionary("target",node["_sourceType"])
    target_name = enum_dictionary("target",node["_targetType"])
    damage_name = analyze_damage(node) # 直接把整个node传参进去
    result = {
        "main" : f"让{source_name}对{target_name}造成"
    }
    # 默认倍率不为0
    if node['_atkScaleVar'] != None and node['_atkScaleVar'] != "":
        result["main"] += f" [{node['_atkScaleVar']}] 倍率的{damage_name}"
        if node["_defaultAtkScale"] != 1:
            default_scale = to_percent(node["_defaultAtkScale"])
            result["main"] += f"（默认{default_scale}）"
    else:
        default_scale = to_percent(node["_defaultAtkScale"])
        result["main"] += f"{default_scale}倍率的{damage_name}"
    # 记录至黑板
    if node["_assignFinalDamageToBB"]:
        if "description" not in result:
            result["description"] = "将最终伤害记录至黑板 [value]"
        else:
            result["description"] += "；将最终伤害记录至黑板 [value]"
    elif node["_assignRealDamageToBB"]: # 和上一个是平行的，不过开了前面那个这里这个会被覆盖掉...
        if "description" not in result:
            result["description"] = "将产生的生命值变化量记录至黑板 [value]"
        else:
            result["description"] += "；将产生的生命值变化量记录至黑板 [value]"
    return result

# 造成无来源伤害
def NoSourceDamage(node,blackboard):
    damage_name = analyze_damage(node,"无来源的") # 直接把整个node传参进去
    if node["_multiplierByKey"] and node["_multiplierKey"] != None and node["_multiplierKey"] != "":
            return {"main" : f"对持有者造成 [{node['_damageKey']}] × [{node['_multiplierKey']}] 点{damage_name}"}
    return {"main" : f"对持有者造成 [{node['_damageKey']}] 点{damage_name}"}

# 造成无来源伤害（新，但毫无区别）
def NoSourceDamageNew(node,blackboard):
    damage_name = analyze_damage(node,"无来源的") # 直接把整个node传参进去
    if node["_multiplierByKey"] and node["_multiplierKey"] != None and node["_multiplierKey"] != "":
            return {"main" : f"对持有者造成 [{node['_damageKey']}] × [{node['_multiplierKey']}] 点{damage_name}"}
    return {"main" : f"对持有者造成 [{node['_damageKey']}] 点{damage_name}"}

# 造成固定值伤害
def FixedValueDamage(node,blackboard):
    # 未解析参数：_devideDamageFromAbilityCnt
    source_name = enum_dictionary("target",node["_damageSourceType"])
    target_name = enum_dictionary("target",node["_damageTargetType"])
    damage_name = analyze_damage(node,"预计算") # 直接把整个node传参进去
    result = {}
    features = []
    multiplier = ""
    if node["_triggerOnCalculateDamage"]:
        features.append("会触发伤害计算时事件")
    if node["_multiplierByKey"] and node["_multiplierKey"] != None and node["_multiplierKey"] != "":
        multiplier = " × " + node["_multiplierKey"]
    # 记录至黑板
    if node["_assignFinalDamageToBB"]:
        features.append("将最终伤害记录至黑板 [value]")
    elif node["_assignRealDamageToBB"]: # 和上一个是平行的，不过开了前面那个这里这个会被覆盖掉...
        features.append("将产生的生命值变化量记录至黑板 [value]")
    
    if len(features) > 0:
        result["description"] = "；".join(features)
    formula = f"[{node['_damageKey']}]{multiplier}"
    if node["_atkScaleKey"] != None and node["_atkScaleKey"] != "" and node["_atkScaleKey"] != "_":
        formula += f" × [{node['_atkScaleKey']}]" 
    if node["_noSourceDamage"]:
        result["main"] = f"对{target_name}造成 {formula} 点{damage_name}"
    else:
        result["main"] = f"令{source_name}对{target_name}造成 {formula} 点的{damage_name}"
    return result

# 造成基于某种属性的伤害（主要由刻俄柏与泡泡使用）
def DamageViaAttr(node,blackboard):
    source_name = enum_dictionary("target",node["_sourceType"])
    target_name = enum_dictionary("target",node["_targetType"])
    attribute = enum_dictionary("attribute",node["_attributeType"])+"属性"
    damage_name = analyze_damage(node) # 直接把整个node传参进去
    scale = "100%"
    multiplier = ""
    if node["_blackboardKey"] != None and node["_blackboardKey"] != "": # 属性倍率
        scale = node["_blackboardKey"]
    if node["_multiplierByKey"]:
        multiplier = f" × [{node['_multiplierKey']}]"
    result = {
            "main" : f"令{source_name}对{target_name}造成 [{scale}] 倍率的预计算的{damage_name}"
        }
    if not node["_getAttrFromTarget"]: #这个参数是反的，关了才FromTarget，开了就FromSource，神经病
        result["main"] = f"取{target_name}的 {attribute}{multiplier} 作为\"攻击力\"，依此" + result["main"]
    elif node["_attributeType"] != "ATK" or multiplier != "":
        result["main"] = f"取{source_name}的 {attribute}{multiplier} 作为\"攻击力\"，依此" + result["main"]
    else:
        result["main"] = f"使用{source_name}的攻击力，" + result["main"]
    return result

# 根据记录生命值，制造一次伤害来匹配记录的生命值
def FetchHpToBlackboard(node,blackboard):
    target_name = enum_dictionary("target",node["_targetType"])
    damage_type = enum_dictionary("damage_type",node["_damageType"])
    if node["_skipModifierEvent"]:
        if node["_damageType"] == "PURE":
            damage_type = "生命流失"
        else:
            damage_type += "流失"
    else:
        damage_type = damage_type + "普通伤害"
    hp_type = "生命比例（伤害值 = 当前比例 - 目标比例）" if node["_isHpRatio"] else "生命值（伤害值 = 当前生命值 - 目标生命值）"
    if node["_buffNameOfBlackboard"] != None and node["_buffNameOfBlackboard"] != "":
        return {
            "main" : f"对{target_name}造成一次{damage_type}，以此来匹配记录的{hp_type}",
            "description" : f"使用{target_name}的 {node['_buffNameOfBlackboard']} Buff黑板上的{node['_blackboardStr']}的值作为{hp_type}"
        }
    else:
        return {
            "main" : f"对{target_name}造成一次{damage_type}，以此来匹配记录黑板上（{node['_blackboardStr']}）记录的{hp_type}"
        }

# 根据最大生命值，制造一次伤害
def DamageViaMaxHpRatio(node,blackboard):
    target_name = enum_dictionary("target",node["_targetType"])
    damage_num = "造成 其最大生命值 × [hp_ratio] "
    damage_name = analyze_damage(node,"预计算") # 直接把整个node传参进去
    features = []
    if node["_getMaxHpFromTarget"]: # 开了这个时以自己的最大生命值为准（怎么和参数名字反的）
        damage_num = "造成 Buff来源最大生命值 × [hp_ratio] "
    result = {
        "main" : f"对{target_name}造成{damage_num}的{damage_name}"
    }
    if len(features) > 0:
        result["description"] = "；".join(features)
    return result

# 根据当前生命值，制造一次伤害
def DamageViaCurHpRatio(node,blackboard):
    target_name = enum_dictionary("target",node["_targetType"])
    damage_num = "造成 来源当前生命值 × [hp_ratio] "
    damage_name = analyze_damage(node,"预计算") # 直接把整个node传参进去
    features = []
    if node["_damageNoLessThanValueBasedOnSourceAtk"]:
        if node["_atkScaleKey"] != "":
            damage_num += f"或 来源攻击力 × [{node['_atkScaleKey']}] "
        else:
            damage_num += f"或 来源攻击力 × 100% "
        features.append("伤害在两者间取高")
    if node["_ceilingDamageToInt"]:
        features.append("伤害量向上取整")
    if node["_triggerOnCalculateDamage"]:
        features.append("会触发伤害计算时事件")
    result = {
        "main" : f"对{target_name}造成{damage_num}的{damage_name}"
    }
    if len(features) > 0:
        result["description"] = "；".join(features)
    return result

# 根据移动距离差，制造一次伤害
def DamageByDistance(node,blackboard):
    # 未解析参数：_isInit
    source_name = enum_dictionary("target",node["_sourceType"])
    target_name = enum_dictionary("target",node["_targetType"])
    damage_type = enum_dictionary("damage_type",node["_damageType"])
    attack_type = enum_dictionary("attack_type",node["_attackType"])
    return {
        "main" : f"计算两次调用间{target_name}的\"总移动距离\"差，令{source_name}对{target_name}造成一次 [value] × 距离差(格数) 的预计算{attack_type}{damage_type}伤害",
        "description" : "\"总移动距离\"每5帧更新一次，首次调用、距离差为0、或大于4格时不造成伤害；伤害不受攻击力倍率与附加攻击力影响"
    }

# 造成群体伤害
def AOEDamage(node,blackboard):
    # 未解析参数：_createEffect、_hitEffectKey、_hitEffectUseSourceFaceTo
    source_name = enum_dictionary("target",node["_sourceType"])
    target_name = enum_dictionary("target",node["_targetType"])
    damage_name = "伤害"
    damage = f" {source_name}攻击力 "
    if node["_useDamageFromBB"]:
        damage_name = analyze_damage(node,"预计算") # 直接把整个node传参进去
        damage_key = node['_damageKey'] if node['_damageKey'] != "" else "value"
        if damage_key in blackboard:
            if node["_damageScale"] != None and node["_damageScale"] != "":
                damage = f"{float(blackboard['damage_key']) * float(node['_damageScale'])}] 点"
            else:
                damage = f" {blackboard['damage_key']} 点"
        else:
            damage = f" [{damage_key}] "
            if node["_damageScale"] != None and node["_damageScale"] != "":
                damage = damage + f" × [{node['_damageScale']}] 点"
    else:
        damage_name = analyze_damage(node) # 直接把整个node传参进去
        if node["_damageScale"] != None and node["_damageScale"] != "":
            damage = damage + f" × [{node['_damageScale']}] 点"
    features = []
    selector = ""
    select_num = ""
    # 处理选择几个目标
    if node["_maxTargetCountKey"] != None and node["_maxTargetCountKey"] != "":
        if node["_maxTargetCountKey"] in blackboard:
            select_num = f"{int(blackboard[node['_maxTargetCountKey']])}名"
        else:
            select_num = f" [{node['_maxTargetCountKey']}] 名"

    # 处理“用什么选择目标”
    if node["_useRadius"]:
        target_options = analyze_target_options(node["_targetOptions"])
        selector = f"对位于{target_name}半径{node['_radius']}内的{select_num}{target_options['main']}"
        if "description" in target_options:
            features.append(target_options["description"])
        features.append("中点判定")
    elif node["_useAbilitySelector"]:
        if node["_abilityName"] != None:
            selector = f"使用来源的{node['_abilityName']}选择器，对选中的{select_num}目标"
        else:
            selector = f"使用来源的默认选择器，对选中的{select_num}目标"
    else: # 使用网格范围
        target_options = analyze_target_options(node["_targetOptions"])
        range_id = "[range_id]"
        if node["_rangeId"] != None:
            range_id += f"（默认{node['_rangeId']}）"
        selector = f"对位于{target_name}周边{range_id}范围的{select_num}{target_options['main']}"
        if "description" in target_options:
            features.append(target_options["description"])
        features.append("格子判定")
    result = {
        "main" : selector + "分别造成" + damage + damage_name
    }
    # 额外特性
    #if node["_maxTargetCountKey"]:
    #    features.append(f"最大目标数取自[{node['_maxTargetCountKey']}]")
    if node["_excludeTarget"]:
        features.append(f"排除{target_name}")
    if node["_checkTargetAlive"]:
        features.append(f"生效前检查{target_name}是否存活")
    if node["_filterType"] not in ["ALL",""] and (node["_useRadius"] or not node["_useAbilitySelector"]):
        features.append(f"使用 {node['_filterType']} 过滤器排序")
    if len(features) > 0:
        result["description"] = "；".join(features)
    # 附加buff
    if node["_buffs"] != None and len(node["_buffs"]) > 0:
        if len(node["_buffs"]) > 1:
            result["children"] = [{"main" : "...并对每个目标创建以下这些Buff："}]
            for buff in node["_buffs"]:
                result["children"].append(analyze_buff(buff,blackboard,blackboard))
        else:
            buff = analyze_buff(node["_buffs"][0])
            buff["main"] = "...并对每个目标创建Buff："+buff["main"]
            result["children"] = [buff]
    # 返回
    return result

# 持续流血 - 重置
def BleedingDamageIncreasingReset(node,blackboard):
    return {"main" : "\"持续流血\"：重置流血计算时间（设 [dynamic] = 0.0）"}

# 持续流血
def BleedingDamagePerSec(node,blackboard):
    damage_prefix = ""
    damage = ""
    if node["_elementDamageType"] != "NONE": # 损伤模式
        damage = enum_dictionary("element",node["_elementDamageType"]) + "损伤" # 那我问你环境元素损伤呢？
    else:
        damage = analyze_damage(node)
    damage_formula = ""
    if node["_isRatioToMaxHp"]: # 基于生命值上限
        damage_prefix = "生命值一定比例的"
        if node["_isIncreasingToCap"]: # 逐渐提升
            damage_prefix = "随时间逐渐增加的、" + damage_prefix
            if node["_baseDamageKey"] != None and node["_baseDamageKey"] != "":
                damage_formula = f"([{node['_damageKey']}] × min([dynamic] / [{node['_durationToIncreaseKey']}] , 1) + {node['_baseDamageKey']}) × 持有者的最大生命值"
            else:
                damage_formula = f"[{node['_damageKey']}] × min([dynamic] / [{node['_durationToIncreaseKey']}] , 1) × 持有者的最大生命值"
        else:
            if node["_baseDamageKey"] != None and node["_baseDamageKey"] != "":
                damage_formula = f"([{node['_damageKey']}] + {node['_baseDamageKey']}) × 持有者的最大生命值"
            else:
                damage_formula = f"[{node['_damageKey']}] × 持有者的最大生命值"
    else: # 普通数值
        if node["_isIncreasingToCap"]: # 逐渐提升
            damage_prefix = "随时间逐渐增加的"
            if node["_baseDamageKey"] != None and node["_baseDamageKey"] != "":
                damage_formula = f"[{node['_damageKey']}] × min([dynamic] / [{node['_durationToIncreaseKey']}] , 1) + {node['_baseDamageKey']}"
            else:
                damage_formula = f"[{node['_damageKey']}] × min([dynamic] / [{node['_durationToIncreaseKey']}] , 1)"
        else:
            if node["_baseDamageKey"] != None and node["_baseDamageKey"] != "":
                damage_formula = f"[{node['_damageKey']}] + {node['_baseDamageKey']}"
            else:
                damage_formula = f"[{node['_damageKey']}]"
    result = {
        "main" : f"\"持续流血\"：令持有者受到{damage_prefix}{damage}：",
        "children" : [
            {"main" : f"造成 {damage_formula} 的伤害"}
        ]
    }
    if node["_isIncreasingToCap"]:
        result["children"] = [{"main" : "令 [dynamic] += 本Buff的触发间隔","description" : "因此该黑板值在\"Buff每次触发时\"通常等效于\"Buff直至现在已经过时间\""}] + result["children"]
    return result

# 反弹伤害
def InverseDamage(node,blackboard):
    source_name = enum_dictionary("target",node["_sourceType"]) if node["_hasSource"] else ""
    if node["_sourceType"] == "BUFF_SOURCE": # 防止混淆
        source_name = "BUFF来源"
    damage = analyze_damage(node)
    result = {
        "main" : f"\"反弹伤害\"：寻找此次伤害的来源，",
        "description" : "反弹的伤害与原本伤害的施加途径相同"
    }
    if node["_sideMask"] != "ALL":
        side_type = enum_dictionary("side_type_relative",node["_sideMask"])
        if node["_sourceType"] == "MODIFIER_SOURCE": # 对面的视角（看自己？？？）
            view_name = enum_dictionary("target",node["_sourceType"])
            result["main"] = result["main"] + f"若伤害来源与其自身为{side_type}，"
        elif node["_sourceType"] != "BUFF_OWNER" and node["_sourceType"] != "MODIFIER_TARGET": # 其他人的视角
            view_name = enum_dictionary("target",node["_sourceType"])
            result["main"] = result["main"] + f"若伤害来源与{view_name}为{side_type}，"
        else: # 自己的视角
            result["main"] = result["main"] + f"若伤害来源为{side_type}，"
    if node["_fixValue"]: # 固定值反伤模式
        result["main"] = result["main"] + f"对伤害来源造成{node['_damageValueKey']} × [atk_scale] 的无来源、预计算{damage}"
        if node["_hasSource"]:
            result["description"] = result["description"] + f"；反弹的伤害来源为{source_name}"
        else:
            result["description"] = result["description"] + f"；反弹的伤害为无来源"
    elif node["_hasSource"]: # 受伤者攻击力一定倍率
        if node["_skipSourceEvent"]:
            damage = "预计算" + damage
        result["main"] = result["main"] + f"对伤害来源造成 {source_name}的攻击力 × [atk_scale] 的{damage}"
        result["description"] = result["description"] + f"；反弹的伤害来源为{source_name}"
    else: # 本次伤害的
        result["main"] = result["main"] + f"对伤害来源造成 此次伤害的当前伤害值 × [atk_scale] 的预计算{damage}"
        result["description"] = result["description"] + f"；反弹的伤害为无来源"
    return result


    
