-- Override of vanilla ui_mp/t6/menus/checkclasses.lua (from zone/all/patch_mp.ff).
-- Keeps all vanilla validation (challenges, attachments, camos, bonuscards, MTX, probation)
-- while replacing the hardcoded maxWeaponIndex = 59 check in CheckItems with
-- Engine.GetLoadoutSlotForItem(itemIndex) so custom weapons in statstable slots >= 60
-- (e.g. 60..78, 85..130+) are not reverted to default class weapons on lobby return.

require("T6.CoDBase")

CoD.CheckClasses = {}

CoD.CheckClasses.checkGameModeMastery = function (playerStats, controller, gametype)
	local modified = false
	local challengeInfo = Engine.GetChallengeInfoForImages(controller, gametype)
	local _unusedLen = #challengeInfo
	local currentChallengeRow = nil
	local challengeStatName = nil
	local currChallengeStatValue = 0
	local unlockedCount = 0
	for _, info in ipairs(challengeInfo) do
		local challengeRow = info.challengeRow
		local tableNum = info.tableNum
		local isLocked = info.isLocked
		if challengeRow ~= nil then
			local tableName = "mp/statsmilestones" .. tableNum + 1 .. ".csv"
			local challengeRef = UIExpression.TableLookupGetColumnValueForRow(controller, tableName, challengeRow, 5)
			if challengeRef == "CHALLENGE_MASTERY_GAMEMODE" then
				currentChallengeRow = info.currentChallengeRow
				currChallengeStatValue = info.currChallengeStatValue
				challengeStatName = info.challengeStatName
			elseif isLocked == false then
				unlockedCount = unlockedCount + 1
			end
		end
	end
	if challengeStatName ~= nil and currChallengeStatValue ~= unlockedCount then
		playerStats.PlayerStatsByGameType[gametype][challengeStatName].challengeValue:set(unlockedCount)
		modified = true
	end
	return modified
end

CoD.CheckClasses.CheckChallenges = function (playerStats, controller)
	local modified = false
	local weaponGroups = {
		{ "weapon_assault", "primary_mastery", 135, 0 },
		{ "weapon_pistol", "secondary_mastery", 75, 0 },
		{ "weapon_smg", "primary_mastery", 90, 0 },
		{ "weapon_lmg", "primary_mastery", 60, 0 },
		{ "weapon_sniper", "primary_mastery", 60, 0 },
		{ "weapon_cqb", "primary_mastery", 60, 0 },
		{ "weapon_launcher", "secondary_mastery", 45, 0 },
		{ "weapon_special", "secondary_mastery", 60, 0 }
	}
	local masteryChallenges = {
		{ "primary_mastery", 0 },
		{ "secondary_mastery", 0 }
	}
	local maxRankXP = CoD.MAX_RANKXP
	local maxPrestige = tonumber(CoD.MAX_PRESTIGE)
	local rankXPStat = playerStats.playerStatsList.RANKXP.statValue
	local pLevelStat = playerStats.playerStatsList.PLEVEL.statValue
	local origRankXP = rankXPStat:get()
	local origPLevel = pLevelStat:get()
	rankXPStat:set(maxRankXP)
	pLevelStat:set(maxPrestige)
	for itemIndex = 0, 84, 1 do
		local challengeValueStat = playerStats.itemStats[itemIndex].stats.challenges.challengeValue
		local _prevValue = challengeValueStat:get()
		if 0 < challengeValueStat:get() then
			local unlockedOptions = 0
			for optionIndex = 1, 14, 1 do
				if not Engine.GetItemOptionLocked(controller, itemIndex, optionIndex) then
					unlockedOptions = unlockedOptions + 1
				end
			end
			if unlockedOptions == 14 then
				unlockedOptions = 15
			end
			if unlockedOptions ~= challengeValueStat:get() then
				challengeValueStat:set(unlockedOptions)
				modified = true
			end
			local dlcName = Engine.GetDLCNameForItem(itemIndex)
			if 0 < unlockedOptions and not dlcName then
				local itemGroup = UIExpression.GetItemGroup(nil, itemIndex)
				if itemGroup and itemGroup ~= "" then
					for _, groupInfo in ipairs(weaponGroups) do
						if string.lower(itemGroup) == groupInfo[1] then
							groupInfo[4] = groupInfo[4] + unlockedOptions
							if groupInfo[3] <= groupInfo[4] then
								for _, masteryInfo in ipairs(masteryChallenges) do
									if string.lower(masteryInfo[1]) == groupInfo[2] then
										masteryInfo[2] = masteryInfo[2] + 1
									end
								end
							end
						end
					end
				end
			end
		end
	end
	for _, groupInfo in ipairs(weaponGroups) do
		local groupChallengeStat = playerStats.groupStats[groupInfo[1]].stats.challenges.challengeValue
		local _prevValue = groupChallengeStat:get()
		if groupChallengeStat:get() ~= groupInfo[4] then
			groupChallengeStat:set(groupInfo[4])
			modified = true
		end
	end
	for _, masteryInfo in ipairs(masteryChallenges) do
		local masteryChallengeStat = playerStats.playerStatsList[masteryInfo[1]].challengeValue
		local _prevValue = masteryChallengeStat:get()
		if masteryChallengeStat:get() ~= masteryInfo[2] then
			masteryChallengeStat:set(masteryInfo[2])
			modified = true
		end
	end
	rankXPStat:set(origRankXP)
	pLevelStat:set(origPLevel)
	if CoD.CheckClasses.checkGameModeMastery(playerStats, controller, "dem") then
		modified = true
	end
	if CoD.CheckClasses.checkGameModeMastery(playerStats, controller, "sd") then
		modified = true
	end
	return modified
end

CoD.CheckClasses.IsItemValid = function (controller, itemIndex, checkPurchased, rankXP)
	if 0 < itemIndex and Engine.ItemIndexValid(itemIndex) == false then
		return false
	elseif checkPurchased and (UIExpression.IsItemPurchased(controller, itemIndex) == 0 or rankXP == 0) then
		return false
	else
		return true
	end
end

CoD.CheckClasses.ClearWeapon = function (customClass, slotName)
	customClass[slotName .. "attachment1"]:set(0)
	customClass[slotName .. "attachment2"]:set(0)
	customClass[slotName .. "attachment3"]:set(0)
	customClass[slotName .. "emblem"]:set(0)
	customClass[slotName .. "camo"]:set(0)
	customClass[slotName .. "tag"]:set(0)
	customClass[slotName .. "reticle"]:set(0)
end

CoD.CheckClasses.ClearSlot = function (customClass, slotName)
	customClass[slotName]:set(0)
end

CoD.CheckClasses.GetEquippedBonusCards = function (playerStats, cacLoadouts, classIndex)
	local customClass = cacLoadouts.customclass[classIndex]
	if customClass == nil then
		return false
	end
	local equipped = {}
	for i = 1, 3, 1 do
		local cardIndex = customClass["bonuscard" .. i]:get()
		local cardRef = UIExpression.GetItemRef(nil, cardIndex)
		if 0 < cardIndex then
			equipped[cardRef] = true
		end
	end
	return equipped
end

CoD.CheckClasses.CheckItems = function (playerStats, controller, cacLoadouts, numClasses, checkPurchased)
	local defaultClassNames = {
		"class_custom_assault",
		"class_custom_smg",
		"class_custom_lmg",
		"class_custom_cqb",
		"class_custom_sniper"
	}
	local modified = false
	local loadoutSlotNames = CoD.CACUtility.loadoutSlotNames
	local customClasses = cacLoadouts.customclass
	local rankXP = playerStats.playerStatsList.RANKXP.statValue:get()
	local minGrenadeIndex = 63
	local maxGrenadeIndex = 78
	for classIndex = 0, numClasses, 1 do
		local customClass = customClasses[classIndex]
		if customClass == nil then
			break
		end
		local equippedBonusCards = CoD.CheckClasses.GetEquippedBonusCards(playerStats, cacLoadouts, classIndex)
		for _, slotName in pairs(loadoutSlotNames) do
			local slotStat = nil
			if string.find(slotName, "killstreak") then
				slotStat = cacLoadouts[slotName]
			else
				slotStat = customClass[slotName]
			end
			if slotStat then
				local itemIndex = slotStat:get()
				if not CoD.CheckClasses.IsItemValid(controller, itemIndex, checkPurchased, rankXP) then
					local defaultClass = defaultClassNames[classIndex % 5 + 1]
					local defaultItemIndex = tonumber(UIExpression.GetDefaultClassSlot(controller, defaultClass, slotName))
					if defaultItemIndex ~= itemIndex then
						modified = true
						slotStat:set(defaultItemIndex)
						if slotName == "primary" or slotName == "secondary" then
							CoD.CheckClasses.ClearWeapon(customClass, slotName)
						end
					end
				elseif slotName == "primary" or slotName == "secondary" then
					if itemIndex == 0 then
						CoD.CheckClasses.ClearWeapon(customClass, slotName)
					else
						local itemLoadoutSlot = Engine.GetLoadoutSlotForItem(itemIndex)
						if itemLoadoutSlot ~= "primary" and itemLoadoutSlot ~= "secondary" then
							local defaultClass = defaultClassNames[classIndex % 5 + 1]
							local defaultItemIndex = tonumber(UIExpression.GetDefaultClassSlot(controller, defaultClass, slotName))
							if defaultItemIndex ~= itemIndex then
								modified = true
								slotStat:set(defaultItemIndex)
								CoD.CheckClasses.ClearWeapon(customClass, slotName)
							end
						else
							local numAttachments = Engine.GetNumAttachments(itemIndex)
							for attachSlot = 0, 2, 1 do
								local attachStat = customClass[slotName .. "attachment" .. attachSlot + 1]
								local attachItemIndex = attachStat:get()
								if numAttachments < attachItemIndex or (checkPurchased and Engine.GetItemAttachmentLocked(controller, itemIndex, attachItemIndex) ~= 0) then
									attachStat:set(0)
								end
							end
							local camoStat = customClass[slotName .. "camo"]
							local camoIndex = camoStat:get()
							if 0 < camoIndex and Engine.GetItemOptionLocked(controller, itemIndex, camoIndex) then
								camoStat:set(0)
							end
						end
					end
				elseif slotName == "primarygrenade" or slotName == "specialgrenade" then
					local countStat = customClass[slotName .. "count"]
					local count = countStat:get()
					if count == 0 then
						customClass[slotName]:set(0)
					elseif 2 < count then
						countStat:set(2)
					end
					if itemIndex ~= 0 and (maxGrenadeIndex < itemIndex or itemIndex < minGrenadeIndex) then
						CoD.CheckClasses.ClearSlot(customClass, slotName)
						modified = true
					end
				end
				if slotName == "primarygrenade" then
					if Engine.GetLoadoutSlotForItem(itemIndex) == "specialgrenade" and equippedBonusCards.bonuscard_two_tacticals ~= true then
						CoD.CheckClasses.ClearSlot(customClass, slotName)
						modified = true
					elseif customClass[slotName .. "count"]:get() == 2 and equippedBonusCards.bonuscard_danger_close ~= true then
						CoD.CheckClasses.ClearSlot(customClass, slotName)
						modified = true
					end
				elseif slotName == "specialty4" then
					if 0 < itemIndex and equippedBonusCards.bonuscard_perk_1_greed ~= true then
						CoD.CheckClasses.ClearSlot(customClass, slotName)
						modified = true
					end
				elseif slotName == "specialty5" then
					if 0 < itemIndex and equippedBonusCards.bonuscard_perk_2_greed ~= true then
						CoD.CheckClasses.ClearSlot(customClass, slotName)
						modified = true
					end
				elseif slotName == "specialty6" then
					if 0 < itemIndex and equippedBonusCards.bonuscard_perk_3_greed ~= true then
						CoD.CheckClasses.ClearSlot(customClass, slotName)
						modified = true
					end
				elseif slotName == "primary" then
					if 0 < customClass[slotName .. "attachment3"]:get() and equippedBonusCards.bonuscard_primary_gunfighter ~= true then
						CoD.CheckClasses.ClearSlot(customClass, slotName .. "attachment3")
						modified = true
					end
				elseif slotName == "secondary" then
					if Engine.GetLoadoutSlotForItem(itemIndex) == "primary" and equippedBonusCards.bonuscard_overkill ~= true then
						CoD.CheckClasses.ClearSlot(customClass, slotName)
						modified = true
					end
					if 0 < customClass[slotName .. "attachment2"]:get() and equippedBonusCards.bonuscard_secondary_gunfighter ~= true then
						CoD.CheckClasses.ClearSlot(customClass, slotName .. "attachment2")
						modified = true
					end
				end
			end
		end
	end
	return modified
end

CoD.CheckClasses.UpdateTrackerLeaderboard = function (controller)
	Engine.ExecNow(controller, "trackerupdate super_offensive 1")
end

CoD.CheckClasses.CheckMTXPurchased = function (controller, playerStats, cacLoadouts)
	local mtxTable = {}
	local mtxCsv = "mp/mtxitems.csv"
	local rowCount = Engine.GetTableRowCount(mtxCsv)
	local mtxNameCol = 0
	local mtxRefCol = 1
	local attachCsv = "mp/attachmentTable.csv"
	local attachMtxCol = 16
	local attachIndexCol = 0
	local modified = false
	for row = 0, rowCount, 1 do
		local mtxRef = UIExpression.TableLookupGetColumnValueForRow(nil, mtxCsv, row, mtxRefCol)
		if 0 < string.len(mtxRef) then
			local rows = Engine.TableFindRows(attachCsv, attachMtxCol, mtxRef)
			if rows ~= nil then
				for _, attachRow in pairs(rows) do
					local optionIndex = UIExpression.TableLookupGetColumnValueForRow(nil, attachCsv, attachRow, attachIndexCol)
					mtxTable[optionIndex] = Engine.HasMTX(controller, mtxRef)
				end
			end
		end
	end
	local numClasses = 9
	local customClasses = cacLoadouts.customclass
	for classIndex = 0, numClasses, 1 do
		local customClass = customClasses[classIndex]
		if customClass == nil then
			break
		end
		if CoD.CheckClasses.CheckMTXItem(customClass, "primarycamo", mtxTable) then
			modified = true
		end
		if CoD.CheckClasses.CheckMTXItem(customClass, "primaryreticle", mtxTable) then
			modified = true
		end
		if CoD.CheckClasses.CheckMTXItem(customClass, "secondarycamo", mtxTable) then
			modified = true
		end
		if CoD.CheckClasses.CheckMTXItem(customClass, "secondaryreticle", mtxTable) then
			modified = true
		end
		if CoD.CheckClasses.CheckMTXItem(customClass, "knifecamo", mtxTable) then
			modified = true
		end
	end
	if modified then
		CoD.CheckClasses.UpdateTrackerLeaderboard(controller)
	end
	return modified
end

CoD.CheckClasses.CheckMTXItem = function (customClass, slotName, mtxTable)
	local slotStat = customClass[slotName]
	local val = slotStat:get()
	local hasMtx = mtxTable[tostring(val)]
	local modified = false
	if hasMtx ~= nil and hasMtx == false then
		slotStat:set(0)
		modified = true
	end
	return modified
end

CoD.CheckClasses.CheckProbation = function (controller, playerStats, cacLoadouts)
	local modified = false
	local publicMax = Dvar.probation_public_probationTime:get() * 60
	local leagueMax = Dvar.probation_league_probationTime:get() * 60
	local publicTime = Engine.GetProbationTime(controller, CoD.GAMEMODE_PUBLIC_MATCH)
	local leagueTime = Engine.GetProbationTime(controller, CoD.GAMEMODE_LEAGUE_MATCH)
	if publicTime < 0 or publicMax < publicTime then
		modified = true
		playerStats.probation.PUBLICMATCH.timeWhenProbationIsDone:set(0)
		playerStats.probation.PUBLICMATCH.count:set(0)
	end
	if leagueTime < 0 or leagueMax < leagueTime then
		modified = true
		playerStats.probation.LEAGUEMATCH.timeWhenProbationIsDone:set(0)
		playerStats.probation.LEAGUEMATCH.count:set(0)
	end
	return modified
end

CoD.CheckClasses.CheckClasses = function (self, event)
	local maxController = 3
	if CoD.isPC then
		maxController = 0
	end
	for controller = 0, maxController, 1 do
		if UIExpression.AreStatsFetched(controller) == 1 then
			local playerStats = Engine.GetPlayerStats(controller)
			local modified = false
			if playerStats then
				local skillRating = playerStats.skill_rating:get()
				if 20 <= skillRating or skillRating <= -20 then
					playerStats.skill_rating:set(0)
					playerStats.skill_variance:set(1)
				end
				local cacLoadouts = playerStats.cacLoadouts
				cacLoadouts.iamacheater:set(0)
				if CoD.CheckClasses.CheckChallenges(playerStats, controller) then
					modified = true
				end
				if CoD.CheckClasses.CheckItems(playerStats, controller, cacLoadouts, 9, true) then
					modified = true
				end
				if CoD.CheckClasses.CheckMTXPurchased(controller, playerStats, cacLoadouts) then
					modified = true
				end
				local customMatchCacLoadouts = playerStats.customMatchCacLoadouts
				if CoD.CheckClasses.CheckItems(playerStats, controller, customMatchCacLoadouts, 5, false) then
					modified = true
				end
				if CoD.CheckClasses.CheckMTXPurchased(controller, playerStats, customMatchCacLoadouts) then
					modified = true
				end
				local leagueCacLoadouts = playerStats.leagueCacLoadouts
				if CoD.CheckClasses.CheckItems(playerStats, controller, leagueCacLoadouts, 5, false) then
					modified = true
				end
				if CoD.CheckClasses.CheckMTXPurchased(controller, playerStats, leagueCacLoadouts) then
					modified = true
				end
				if CoD.CheckClasses.CheckProbation(controller, playerStats, leagueCacLoadouts) then
					modified = true
				end
				if modified then
					Engine.Exec(controller, "uploadstats")
				end
			end
		end
	end
end

if not CoD.statsChecker then
	CoD.statsChecker = LUI.UIElement.new()
	LUI.roots.UIRootFull:addElement(CoD.statsChecker)
end
CoD.statsChecker:registerEventHandler("stats_downloaded", CoD.CheckClasses.CheckClasses)
CoD.statsChecker:registerEventHandler("class_sets_downloaded", CoD.CheckClasses.CheckClasses)
CoD.statsChecker:registerEventHandler("elite_cac_import_popup_closed", CoD.CheckClasses.CheckClasses)
CoD.CheckClasses.CheckClasses()
