import json 

class ParkingLot:
    def __init__(self):
        self.spots = {}
        self.vehicles = {}
        self.members = {}
        self.parkAction = {}
        self.parkCount = 0
        self.motorcyleRate = 1
        self.compactRate = 2
        self.standardRate = 3
        self.oversizedRate = 5
        self.reservations = {}
        self.reservationCount = 0
    
    def addSpot(self,timestamp,spotId,level,spotType)->bool:
        if spotId in self.spots:
            return False
        self.spots[spotId] = {
            'level':level,
            'spotType':spotType,
            'timestamp':timestamp,
            'revenue':0
        }
        return True
    
    def registerVehicle(self, timestamp, vehicleId,licensePlate, vehicleType)->bool:
        if vehicleId in self.vehicles:
            return False
        self.vehicles[vehicleId]= {
            'licensePlate':licensePlate,
            'vehicleType':vehicleType,
            'timestamp':timestamp,
            'membership':None,
            'history': []
        }
        return True
    
    def canPark(self,vehicleType)->list[str]:
        if vehicleType == 'MOTORCYCLE':
            canpark = ['MOTORCYCLE','COMPACT','STANDARD','OVERSIZED']
        elif vehicleType == 'COMPACT':
            canpark = ['COMPACT','STANDARD','OVERSIZED']
        elif vehicleType == 'STANDARD':
            canpark = ['STANDARD','OVERSIZED']
        else:
            canpark = ['OVERSIZED']
        return canpark

    def _isReservedByOthers(self,spotId,vehicleId,timestamp)->bool:
        for rId,info in self.reservations.items():
            if(info['spotId']==spotId and info['vehicleId']!=vehicleId and info['startTime']<=timestamp<info['endTime']):
                return True
        return False


    def park(self,timestamp,vehicleId)-> str|None:
        if vehicleId not in self.vehicles:
            return None
        vehicle = self.vehicles[vehicleId]
        vehicleType = vehicle['vehicleType']
        canpark = self.canPark(vehicleType)
        availableSpots = []
        for spotId,info in self.spots.items():
            exists = next((pId for pId,info in self.parkAction.items() if info['spotId']==spotId),None)
            if not exists and info['spotType'] in canpark:
                spotIdParts = spotId.split('_')
                idNum = int(spotIdParts[1])
                availableSpots.append((spotId,idNum))
        if not availableSpots:
            return None
        availableSpots = sorted(availableSpots,key=lambda x:x[1])
        spotId = []
        for val in availableSpots:
            if not self._isReservedByOthers(val[0],vehicleId,timestamp):
                spotId = val[0]
                break
        if not spotId:
            return None
        parkId = f"park_{self.parkCount}"
        self.parkCount += 1
        self.parkAction[parkId] = {
            'spotId':spotId,
            'vehicleId':vehicleId,
            'startTime':timestamp,
            'endTime':None
        }
        vehicle['history'].append({'action':'PARK','spotId':spotId,'timestamp':timestamp})
        return spotId
    
    def calcuateFee(self,vehicleTye)->int:
        fee = 0 
        if vehicleTye == 'MOTORCYCLE':
            fee = self.motorcyleRate
        elif vehicleTye == 'COMPACT':
            fee = self.compactRate
        elif vehicleTye == 'STANDARD':
            fee = self.standardRate
        else:
            fee = self.oversizedRate
        return fee
    
    def unpark(self,timestamp,vehicleId)->int|False:
        if vehicleId not in self.vehicles:
            return False
        parkId = next((pId for pId,info in self.parkAction.items() if info['vehicleId']==vehicleId),None)
        if not parkId:
            return False
        vehicle = self.vehicles[vehicleId]
        self.parkAction[parkId]['endTime']=timestamp
        spotId = self.parkAction[parkId]['spotId']
        duration = timestamp - self.parkAction[parkId]['startTime']
        base = duration * self.calcuateFee(vehicle['vehicleType'])
        tier = vehicle['membership']
        discounts = {'BRONZE': 0.10, 'SILVER': 0.20, 'GOLD': 0.35}
        if tier in discounts:
            base = int(base * (1 - discounts[tier]))
        self.spots[spotId]['revenue'] += base
        vehicle['history'].append({'action':'UNPARK','spotId':spotId,'timestamp':timestamp})
        del self.parkAction[parkId]
        return duration
       

    def getFee(self,timestamp,vehicleId)->int|None:
        if vehicleId not in self.vehicles:
            return None
        vehicle = self.vehicles[vehicleId]
        parkId = next((pId for pId,info in self.parkAction.items() if info['vehicleId']==vehicleId),None)
        if not parkId:
            return None
        parkInfo = self.parkAction[parkId]
        duration = timestamp - parkInfo['startTime']
        fee = self.calcuateFee(vehicle['vehicleType'])
        base =  duration * fee
        tier = vehicle['membership']
        discounts = {'BRONZE': 0.10, 'SILVER': 0.20, 'GOLD': 0.35}
        if tier in discounts:
            base = int(base * (1-discounts[tier]))
        return base
    
    def getAvailableSpots(self,timestamp,vehicleType,limit)->list[str]:
        cp = self.canPark(vehicleType)
        availableSpots = []
        for spotId,info in self.spots.items():
            exists = next((pId for pId,info in self.parkAction.items() if info['spotId']==spotId),None)
            if not exists and info['spotType'] in cp:
                spotIdParts = spotId.split('_')
                idNum = int(spotIdParts[1])
                availableSpots.append((spotId,idNum,info['level']))
        availableSpots = sorted(availableSpots,key=lambda x:(x[2],x[1]))
        return [val[0] for val in availableSpots[:limit]]
    
    def getAvailableSpotsNoLimit(self,timestamp,vehicleType)->list[str]:
        cp = self.canPark(vehicleType)
        availableSpots = []
        for spotId,info in self.spots.items():
            exists = next((pId for pId,info in self.parkAction.items() if info['spotId']==spotId),None)
            if not exists and info['spotType'] in cp:
                spotIdParts = spotId.split('_')
                idNum = int(spotIdParts[1])
                availableSpots.append((spotId,idNum,info['level']))
        availableSpots = sorted(availableSpots,key=lambda x:(x[2],x[1]))
        return [val[0] for val in availableSpots]
    
    def getLevelStats(self,timestamp,level)->str:
        spotIds = [sId for sId,info in self.spots.items() if info['level']==level]
        totalCount = len(spotIds)
        occupied = [pId for pId,info in self.parkAction.items() if info['spotId'] in spotIds]
        occupiedCount = len(occupied)
        availableCount = totalCount - occupiedCount
        return json.dumps({'total':totalCount,'occupied':occupiedCount,'available':availableCount})
    

    def registerMember(self,timestamp,vehicleId,tier)->bool:
        if vehicleId not in self.vehicles:
            return False
        self.vehicles[vehicleId]['membership']=tier
        return True
    
    def reserveSpot(self,timestamp,vehicleId,spotId,startTime,endTime)->str|None:
        if vehicleId not in self.vehicles or spotId not in self.spots:
            return None
        
        for rId, info in self.reservations.items():
            if info['spotId'] == spotId:
                if not (endTime <= info['startTime'] or info['endTime'] <= startTime):
                    return None
                
        
        vehicle = self.vehicles[vehicleId]
        resId = f"res_{self.reservationCount}"
        self.reservationCount += 1
        self.reservations[resId] = {
            'timestamp':timestamp,
            'spotId':spotId,
            'vehicleId':vehicleId,
            'startTime':startTime,
            'endTime':endTime
        }
        return resId
    
    def cancelReservation(self,timestamp,reservationId)->bool:
        if reservationId not in self.reservations:
            return False
        del self.reservations[reservationId]
        return True
    
    def getTopEarningSpots(self,timestamp,n) -> list[str]:
        spotsTuple = [(sId,info['revenue']) for sId,info in self.spots.items()]
        spotsTuple = sorted(spotsTuple,key=lambda x:(-x[1],x[0]))
        return [val[0] for val in spotsTuple[:n]]
    

    def getOccupancyByLevel(self,timestamp)->list[str]:
        levelFreq = {}
        for spId,info in self.spots.items():
            if info['level'] not in levelFreq:
                levelFreq[info['level']] = {'total':0,'occupied':0}
            levelFreq[info['level']]['total']+=1
            exist = next((pId for pId,info in self.parkAction.items() if info['spotId']==spId),None)
            if exist:
                levelFreq[info['level']]['occupied']+=1
        levelPercentage = [(lvl,(info['occupied']/info['total'])*100) for lvl,info in levelFreq.items()]
        levelPercentage = sorted(levelPercentage,key=lambda x:x[0])
        return [f"{val[0]}:{round(val[1])}%" for val in levelPercentage]
    
    def getVehicleHistory(self,timestamp,vehicleId,startTime,endTime)->list[str]:
        if vehicleId not in self.vehicles:
            return []
        vehicle = self.vehicles[vehicleId]
        return [f"{val['action']}:{val['spotId']}@{val['timestamp']}" for val in sorted(vehicle['history'],key=lambda x:x['timestamp']) if startTime<=val['timestamp']<=endTime]

    


    





if __name__ == "__main__":
    pl= ParkingLot()
    assert(pl.addSpot(1,"spot_1",1,"COMPACT")) == True
    assert(pl.addSpot(1,"spot_1",1,"COMPACT")) == False
    assert(pl.addSpot(1,"spot_2",1,"STANDARD")) == True
    assert(pl.registerVehicle(1,'vehicle_1','license1',"COMPACT")) == True
    print(pl.park(2,'vehicle_1'))
    print(pl.unpark(4,'vehicle_1'))


    
    
        