# Java API

Use the [1.0.0 Java provider](https://github.com/cbchoi/gorti/tree/1.0.0/javasdk) on the application classpath. Call the [RTIambassador](#rtiambassador) to invoke services. Implement [FederateAmbassador](#federateambassador) callbacks to handle incoming messages. The signatures list argument types in order, overloads and declared exceptions. An interface declaration does not establish provider support for every option.

```java
RTIambassador rti = RtiFactoryFactory.getRtiFactory().getRtiAmbassador();
rti.connect(callbacks, CallbackModel.HLA_EVOKED, endpoint);
```

Here `callbacks` implements FederateAmbassador and `endpoint` is the server address, for example `grpc://127.0.0.1:8442`. With this provider use evoked callbacks, not immediate dispatch: call [evokeMultipleCallbacks](#evokemultiplecallbacks) to process pending events. See the [exchange federate](https://github.com/cbchoi/gorti/blob/1.0.0/javasdk/client/src/main/java/org/gorti/examples/ExchangeFederate.java).

## RTIambassador

### abortFederationRestore

```java
void abortFederationRestore()
    throws RestoreNotInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### abortFederationSave

```java
void abortFederationSave()
    throws SaveNotInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### associateRegionsForUpdates

```java
void associateRegionsForUpdates(ObjectInstanceHandle, AttributeSetRegionSetPairList)
    throws InvalidRegionContext, RegionNotCreatedByThisFederate, InvalidRegion, AttributeNotDefined, ObjectInstanceNotKnown, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### attributeOwnershipAcquisition

```java
void attributeOwnershipAcquisition(ObjectInstanceHandle, AttributeHandleSet, byte[])
    throws AttributeNotPublished, ObjectClassNotPublished, FederateOwnsAttributes, AttributeNotDefined, ObjectInstanceNotKnown, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### attributeOwnershipAcquisitionIfAvailable

```java
void attributeOwnershipAcquisitionIfAvailable(ObjectInstanceHandle, AttributeHandleSet)
    throws AttributeAlreadyBeingAcquired, AttributeNotPublished, ObjectClassNotPublished, FederateOwnsAttributes, AttributeNotDefined, ObjectInstanceNotKnown, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### attributeOwnershipDivestitureIfWanted

```java
AttributeHandleSet attributeOwnershipDivestitureIfWanted(ObjectInstanceHandle, AttributeHandleSet)
    throws AttributeNotOwned, AttributeNotDefined, ObjectInstanceNotKnown, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### attributeOwnershipReleaseDenied

```java
void attributeOwnershipReleaseDenied(ObjectInstanceHandle, AttributeHandleSet)
    throws AttributeNotOwned, AttributeNotDefined, ObjectInstanceNotKnown, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### cancelAttributeOwnershipAcquisition

```java
void cancelAttributeOwnershipAcquisition(ObjectInstanceHandle, AttributeHandleSet)
    throws AttributeAcquisitionWasNotRequested, AttributeAlreadyOwned, AttributeNotDefined, ObjectInstanceNotKnown, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### cancelNegotiatedAttributeOwnershipDivestiture

```java
void cancelNegotiatedAttributeOwnershipDivestiture(ObjectInstanceHandle, AttributeHandleSet)
    throws AttributeDivestitureWasNotRequested, AttributeNotOwned, AttributeNotDefined, ObjectInstanceNotKnown, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### changeAttributeOrderType

```java
void changeAttributeOrderType(ObjectInstanceHandle, AttributeHandleSet, OrderType)
    throws AttributeNotOwned, AttributeNotDefined, ObjectInstanceNotKnown, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### changeInteractionOrderType

```java
void changeInteractionOrderType(InteractionClassHandle, OrderType)
    throws InteractionClassNotPublished, InteractionClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### commitRegionModifications

```java
void commitRegionModifications(RegionHandleSet)
    throws RegionNotCreatedByThisFederate, InvalidRegion, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### confirmDivestiture

```java
void confirmDivestiture(ObjectInstanceHandle, AttributeHandleSet, byte[])
    throws NoAcquisitionPending, AttributeDivestitureWasNotRequested, AttributeNotOwned, AttributeNotDefined, ObjectInstanceNotKnown, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### connect

```java
void connect(FederateAmbassador, CallbackModel, String)
    throws ConnectionFailed, InvalidLocalSettingsDesignator, UnsupportedCallbackModel, AlreadyConnected, CallNotAllowedFromWithinCallback, RTIinternalError;
```

```java
void connect(FederateAmbassador, CallbackModel)
    throws ConnectionFailed, InvalidLocalSettingsDesignator, UnsupportedCallbackModel, AlreadyConnected, CallNotAllowedFromWithinCallback, RTIinternalError;
```

### createFederationExecution

```java
void createFederationExecution(String, java.net.URL[], java.net.URL, String)
    throws CouldNotCreateLogicalTimeFactory, InconsistentFDD, ErrorReadingFDD, CouldNotOpenFDD, ErrorReadingMIM, CouldNotOpenMIM, DesignatorIsHLAstandardMIM, FederationExecutionAlreadyExists, NotConnected, RTIinternalError;
```

```java
void createFederationExecution(String, java.net.URL[], String)
    throws CouldNotCreateLogicalTimeFactory, InconsistentFDD, ErrorReadingFDD, CouldNotOpenFDD, FederationExecutionAlreadyExists, NotConnected, RTIinternalError;
```

```java
void createFederationExecution(String, java.net.URL[], java.net.URL)
    throws InconsistentFDD, ErrorReadingFDD, CouldNotOpenFDD, ErrorReadingMIM, CouldNotOpenMIM, DesignatorIsHLAstandardMIM, FederationExecutionAlreadyExists, NotConnected, RTIinternalError;
```

```java
void createFederationExecution(String, java.net.URL[])
    throws InconsistentFDD, ErrorReadingFDD, CouldNotOpenFDD, FederationExecutionAlreadyExists, NotConnected, RTIinternalError;
```

```java
void createFederationExecution(String, java.net.URL)
    throws InconsistentFDD, ErrorReadingFDD, CouldNotOpenFDD, FederationExecutionAlreadyExists, NotConnected, RTIinternalError;
```

### createRegion

```java
RegionHandle createRegion(DimensionHandleSet)
    throws InvalidDimensionHandle, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### deleteObjectInstance

```java
void deleteObjectInstance(ObjectInstanceHandle, byte[])
    throws DeletePrivilegeNotHeld, ObjectInstanceNotKnown, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

```java
MessageRetractionReturn deleteObjectInstance(ObjectInstanceHandle, byte[], LogicalTime)
    throws InvalidLogicalTime, DeletePrivilegeNotHeld, ObjectInstanceNotKnown, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### deleteRegion

```java
void deleteRegion(RegionHandle)
    throws RegionInUseForUpdateOrSubscription, RegionNotCreatedByThisFederate, InvalidRegion, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### destroyFederationExecution

```java
void destroyFederationExecution(String)
    throws FederatesCurrentlyJoined, FederationExecutionDoesNotExist, NotConnected, RTIinternalError;
```

### disableAsynchronousDelivery

```java
void disableAsynchronousDelivery()
    throws AsynchronousDeliveryAlreadyDisabled, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### disableAttributeRelevanceAdvisorySwitch

```java
void disableAttributeRelevanceAdvisorySwitch()
    throws AttributeRelevanceAdvisorySwitchIsOff, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### disableAttributeScopeAdvisorySwitch

```java
void disableAttributeScopeAdvisorySwitch()
    throws AttributeScopeAdvisorySwitchIsOff, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### disableCallbacks

```java
void disableCallbacks()
    throws SaveInProgress, RestoreInProgress, RTIinternalError;
```

### disableInteractionRelevanceAdvisorySwitch

```java
void disableInteractionRelevanceAdvisorySwitch()
    throws InteractionRelevanceAdvisorySwitchIsOff, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### disableObjectClassRelevanceAdvisorySwitch

```java
void disableObjectClassRelevanceAdvisorySwitch()
    throws ObjectClassRelevanceAdvisorySwitchIsOff, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### disableTimeConstrained

```java
void disableTimeConstrained()
    throws TimeConstrainedIsNotEnabled, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### disableTimeRegulation

```java
void disableTimeRegulation()
    throws TimeRegulationIsNotEnabled, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### disconnect

```java
void disconnect()
    throws FederateIsExecutionMember, CallNotAllowedFromWithinCallback, RTIinternalError;
```

### enableAsynchronousDelivery

```java
void enableAsynchronousDelivery()
    throws AsynchronousDeliveryAlreadyEnabled, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### enableAttributeRelevanceAdvisorySwitch

```java
void enableAttributeRelevanceAdvisorySwitch()
    throws AttributeRelevanceAdvisorySwitchIsOn, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### enableAttributeScopeAdvisorySwitch

```java
void enableAttributeScopeAdvisorySwitch()
    throws AttributeScopeAdvisorySwitchIsOn, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### enableCallbacks

```java
void enableCallbacks()
    throws SaveInProgress, RestoreInProgress, RTIinternalError;
```

### enableInteractionRelevanceAdvisorySwitch

```java
void enableInteractionRelevanceAdvisorySwitch()
    throws InteractionRelevanceAdvisorySwitchIsOn, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### enableObjectClassRelevanceAdvisorySwitch

```java
void enableObjectClassRelevanceAdvisorySwitch()
    throws ObjectClassRelevanceAdvisorySwitchIsOn, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### enableTimeConstrained

```java
void enableTimeConstrained()
    throws InTimeAdvancingState, RequestForTimeConstrainedPending, TimeConstrainedAlreadyEnabled, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### enableTimeRegulation

```java
void enableTimeRegulation(LogicalTimeInterval)
    throws InvalidLookahead, InTimeAdvancingState, RequestForTimeRegulationPending, TimeRegulationAlreadyEnabled, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### evokeCallback

```java
boolean evokeCallback(double)
    throws CallNotAllowedFromWithinCallback, RTIinternalError;
```

### evokeMultipleCallbacks

```java
boolean evokeMultipleCallbacks(double, double)
    throws CallNotAllowedFromWithinCallback, RTIinternalError;
```

### federateRestoreComplete

```java
void federateRestoreComplete()
    throws RestoreNotRequested, SaveInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### federateRestoreNotComplete

```java
void federateRestoreNotComplete()
    throws RestoreNotRequested, SaveInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### federateSaveBegun

```java
void federateSaveBegun()
    throws SaveNotInitiated, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### federateSaveComplete

```java
void federateSaveComplete()
    throws FederateHasNotBegunSave, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### federateSaveNotComplete

```java
void federateSaveNotComplete()
    throws FederateHasNotBegunSave, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### flushQueueRequest

```java
void flushQueueRequest(LogicalTime)
    throws LogicalTimeAlreadyPassed, InvalidLogicalTime, InTimeAdvancingState, RequestForTimeRegulationPending, RequestForTimeConstrainedPending, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getAttributeHandle

```java
AttributeHandle getAttributeHandle(ObjectClassHandle, String)
    throws NameNotFound, InvalidObjectClassHandle, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getAttributeHandleFactory

```java
AttributeHandleFactory getAttributeHandleFactory()
    throws FederateNotExecutionMember, NotConnected;
```

### getAttributeHandleSetFactory

```java
AttributeHandleSetFactory getAttributeHandleSetFactory()
    throws FederateNotExecutionMember, NotConnected;
```

### getAttributeHandleValueMapFactory

```java
AttributeHandleValueMapFactory getAttributeHandleValueMapFactory()
    throws FederateNotExecutionMember, NotConnected;
```

### getAttributeName

```java
String getAttributeName(ObjectClassHandle, AttributeHandle)
    throws AttributeNotDefined, InvalidAttributeHandle, InvalidObjectClassHandle, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getAttributeSetRegionSetPairListFactory

```java
AttributeSetRegionSetPairListFactory getAttributeSetRegionSetPairListFactory()
    throws FederateNotExecutionMember, NotConnected;
```

### getAutomaticResignDirective

```java
ResignAction getAutomaticResignDirective()
    throws FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getAvailableDimensionsForClassAttribute

```java
DimensionHandleSet getAvailableDimensionsForClassAttribute(ObjectClassHandle, AttributeHandle)
    throws AttributeNotDefined, InvalidAttributeHandle, InvalidObjectClassHandle, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getAvailableDimensionsForInteractionClass

```java
DimensionHandleSet getAvailableDimensionsForInteractionClass(InteractionClassHandle)
    throws InvalidInteractionClassHandle, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getDimensionHandle

```java
DimensionHandle getDimensionHandle(String)
    throws NameNotFound, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getDimensionHandleFactory

```java
DimensionHandleFactory getDimensionHandleFactory()
    throws FederateNotExecutionMember, NotConnected;
```

### getDimensionHandleSet

```java
DimensionHandleSet getDimensionHandleSet(RegionHandle)
    throws InvalidRegion, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getDimensionHandleSetFactory

```java
DimensionHandleSetFactory getDimensionHandleSetFactory()
    throws FederateNotExecutionMember, NotConnected;
```

### getDimensionName

```java
String getDimensionName(DimensionHandle)
    throws InvalidDimensionHandle, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getDimensionUpperBound

```java
long getDimensionUpperBound(DimensionHandle)
    throws InvalidDimensionHandle, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getFederateHandle

```java
FederateHandle getFederateHandle(String)
    throws NameNotFound, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getFederateHandleFactory

```java
FederateHandleFactory getFederateHandleFactory()
    throws FederateNotExecutionMember, NotConnected;
```

### getFederateHandleSetFactory

```java
FederateHandleSetFactory getFederateHandleSetFactory()
    throws FederateNotExecutionMember, NotConnected;
```

### getFederateName

```java
String getFederateName(FederateHandle)
    throws InvalidFederateHandle, FederateHandleNotKnown, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getHLAversion

```java
String getHLAversion();
```

### getInteractionClassHandle

```java
InteractionClassHandle getInteractionClassHandle(String)
    throws NameNotFound, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getInteractionClassHandleFactory

```java
InteractionClassHandleFactory getInteractionClassHandleFactory()
    throws FederateNotExecutionMember, NotConnected;
```

### getInteractionClassName

```java
String getInteractionClassName(InteractionClassHandle)
    throws InvalidInteractionClassHandle, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getKnownObjectClassHandle

```java
ObjectClassHandle getKnownObjectClassHandle(ObjectInstanceHandle)
    throws ObjectInstanceNotKnown, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getObjectClassHandle

```java
ObjectClassHandle getObjectClassHandle(String)
    throws NameNotFound, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getObjectClassHandleFactory

```java
ObjectClassHandleFactory getObjectClassHandleFactory()
    throws FederateNotExecutionMember, NotConnected;
```

### getObjectClassName

```java
String getObjectClassName(ObjectClassHandle)
    throws InvalidObjectClassHandle, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getObjectInstanceHandle

```java
ObjectInstanceHandle getObjectInstanceHandle(String)
    throws ObjectInstanceNotKnown, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getObjectInstanceHandleFactory

```java
ObjectInstanceHandleFactory getObjectInstanceHandleFactory()
    throws FederateNotExecutionMember, NotConnected;
```

### getObjectInstanceName

```java
String getObjectInstanceName(ObjectInstanceHandle)
    throws ObjectInstanceNotKnown, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getOrderName

```java
String getOrderName(OrderType)
    throws InvalidOrderType, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getOrderType

```java
OrderType getOrderType(String)
    throws InvalidOrderName, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getParameterHandle

```java
ParameterHandle getParameterHandle(InteractionClassHandle, String)
    throws NameNotFound, InvalidInteractionClassHandle, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getParameterHandleFactory

```java
ParameterHandleFactory getParameterHandleFactory()
    throws FederateNotExecutionMember, NotConnected;
```

### getParameterHandleValueMapFactory

```java
ParameterHandleValueMapFactory getParameterHandleValueMapFactory()
    throws FederateNotExecutionMember, NotConnected;
```

### getParameterName

```java
String getParameterName(InteractionClassHandle, ParameterHandle)
    throws InteractionParameterNotDefined, InvalidParameterHandle, InvalidInteractionClassHandle, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getRangeBounds

```java
RangeBounds getRangeBounds(RegionHandle, DimensionHandle)
    throws RegionDoesNotContainSpecifiedDimension, InvalidRegion, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getRegionHandleSetFactory

```java
RegionHandleSetFactory getRegionHandleSetFactory()
    throws FederateNotExecutionMember, NotConnected;
```

### getTimeFactory

```java
LogicalTimeFactory getTimeFactory()
    throws FederateNotExecutionMember, NotConnected;
```

### getTransportationTypeHandle

```java
TransportationTypeHandle getTransportationTypeHandle(String)
    throws InvalidTransportationName, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getTransportationTypeHandleFactory

```java
TransportationTypeHandleFactory getTransportationTypeHandleFactory()
    throws FederateNotExecutionMember, NotConnected;
```

### getTransportationTypeName

```java
String getTransportationTypeName(TransportationTypeHandle)
    throws InvalidTransportationType, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getUpdateRateValue

```java
double getUpdateRateValue(String)
    throws InvalidUpdateRateDesignator, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### getUpdateRateValueForAttribute

```java
double getUpdateRateValueForAttribute(ObjectInstanceHandle, AttributeHandle)
    throws ObjectInstanceNotKnown, AttributeNotDefined, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### isAttributeOwnedByFederate

```java
boolean isAttributeOwnedByFederate(ObjectInstanceHandle, AttributeHandle)
    throws AttributeNotDefined, ObjectInstanceNotKnown, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### joinFederationExecution

```java
FederateHandle joinFederationExecution(String, String, String, java.net.URL[])
    throws CouldNotCreateLogicalTimeFactory, FederateNameAlreadyInUse, FederationExecutionDoesNotExist, InconsistentFDD, ErrorReadingFDD, CouldNotOpenFDD, SaveInProgress, RestoreInProgress, FederateAlreadyExecutionMember, NotConnected, CallNotAllowedFromWithinCallback, RTIinternalError;
```

```java
FederateHandle joinFederationExecution(String, String, java.net.URL[])
    throws CouldNotCreateLogicalTimeFactory, FederationExecutionDoesNotExist, InconsistentFDD, ErrorReadingFDD, CouldNotOpenFDD, SaveInProgress, RestoreInProgress, FederateAlreadyExecutionMember, NotConnected, CallNotAllowedFromWithinCallback, RTIinternalError;
```

```java
FederateHandle joinFederationExecution(String, String, String)
    throws CouldNotCreateLogicalTimeFactory, FederateNameAlreadyInUse, FederationExecutionDoesNotExist, SaveInProgress, RestoreInProgress, FederateAlreadyExecutionMember, NotConnected, CallNotAllowedFromWithinCallback, RTIinternalError;
```

```java
FederateHandle joinFederationExecution(String, String)
    throws CouldNotCreateLogicalTimeFactory, FederationExecutionDoesNotExist, SaveInProgress, RestoreInProgress, FederateAlreadyExecutionMember, NotConnected, CallNotAllowedFromWithinCallback, RTIinternalError;
```

### listFederationExecutions

```java
void listFederationExecutions()
    throws NotConnected, RTIinternalError;
```

### localDeleteObjectInstance

```java
void localDeleteObjectInstance(ObjectInstanceHandle)
    throws OwnershipAcquisitionPending, FederateOwnsAttributes, ObjectInstanceNotKnown, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### modifyLookahead

```java
void modifyLookahead(LogicalTimeInterval)
    throws InvalidLookahead, InTimeAdvancingState, TimeRegulationIsNotEnabled, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### negotiatedAttributeOwnershipDivestiture

```java
void negotiatedAttributeOwnershipDivestiture(ObjectInstanceHandle, AttributeHandleSet, byte[])
    throws AttributeAlreadyBeingDivested, AttributeNotOwned, AttributeNotDefined, ObjectInstanceNotKnown, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### nextMessageRequest

```java
void nextMessageRequest(LogicalTime)
    throws LogicalTimeAlreadyPassed, InvalidLogicalTime, InTimeAdvancingState, RequestForTimeRegulationPending, RequestForTimeConstrainedPending, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### nextMessageRequestAvailable

```java
void nextMessageRequestAvailable(LogicalTime)
    throws LogicalTimeAlreadyPassed, InvalidLogicalTime, InTimeAdvancingState, RequestForTimeRegulationPending, RequestForTimeConstrainedPending, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### normalizeFederateHandle

```java
long normalizeFederateHandle(FederateHandle)
    throws InvalidFederateHandle, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### normalizeServiceGroup

```java
long normalizeServiceGroup(ServiceGroup)
    throws InvalidServiceGroup, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### publishInteractionClass

```java
void publishInteractionClass(InteractionClassHandle)
    throws InteractionClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### publishObjectClassAttributes

```java
void publishObjectClassAttributes(ObjectClassHandle, AttributeHandleSet)
    throws AttributeNotDefined, ObjectClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### queryAttributeOwnership

```java
void queryAttributeOwnership(ObjectInstanceHandle, AttributeHandle)
    throws AttributeNotDefined, ObjectInstanceNotKnown, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### queryAttributeTransportationType

```java
void queryAttributeTransportationType(ObjectInstanceHandle, AttributeHandle)
    throws AttributeNotDefined, ObjectInstanceNotKnown, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### queryFederationRestoreStatus

```java
void queryFederationRestoreStatus()
    throws SaveInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### queryFederationSaveStatus

```java
void queryFederationSaveStatus()
    throws RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### queryGALT

```java
TimeQueryReturn queryGALT()
    throws SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### queryInteractionTransportationType

```java
void queryInteractionTransportationType(FederateHandle, InteractionClassHandle)
    throws InteractionClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### queryLITS

```java
TimeQueryReturn queryLITS()
    throws SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### queryLogicalTime

```java
LogicalTime queryLogicalTime()
    throws SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### queryLookahead

```java
LogicalTimeInterval queryLookahead()
    throws TimeRegulationIsNotEnabled, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### registerFederationSynchronizationPoint

```java
void registerFederationSynchronizationPoint(String, byte[])
    throws SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

```java
void registerFederationSynchronizationPoint(String, byte[], FederateHandleSet)
    throws InvalidFederateHandle, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### registerObjectInstance

```java
ObjectInstanceHandle registerObjectInstance(ObjectClassHandle)
    throws ObjectClassNotPublished, ObjectClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

```java
ObjectInstanceHandle registerObjectInstance(ObjectClassHandle, String)
    throws ObjectInstanceNameInUse, ObjectInstanceNameNotReserved, ObjectClassNotPublished, ObjectClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### registerObjectInstanceWithRegions

```java
ObjectInstanceHandle registerObjectInstanceWithRegions(ObjectClassHandle, AttributeSetRegionSetPairList)
    throws InvalidRegionContext, RegionNotCreatedByThisFederate, InvalidRegion, AttributeNotPublished, ObjectClassNotPublished, AttributeNotDefined, ObjectClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

```java
ObjectInstanceHandle registerObjectInstanceWithRegions(ObjectClassHandle, AttributeSetRegionSetPairList, String)
    throws ObjectInstanceNameInUse, ObjectInstanceNameNotReserved, InvalidRegionContext, RegionNotCreatedByThisFederate, InvalidRegion, AttributeNotPublished, ObjectClassNotPublished, AttributeNotDefined, ObjectClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### releaseMultipleObjectInstanceName

```java
void releaseMultipleObjectInstanceName(Set<String>)
    throws ObjectInstanceNameNotReserved, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### releaseObjectInstanceName

```java
void releaseObjectInstanceName(String)
    throws ObjectInstanceNameNotReserved, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### requestAttributeTransportationTypeChange

```java
void requestAttributeTransportationTypeChange(ObjectInstanceHandle, AttributeHandleSet, TransportationTypeHandle)
    throws AttributeAlreadyBeingChanged, AttributeNotOwned, AttributeNotDefined, ObjectInstanceNotKnown, InvalidTransportationType, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### requestAttributeValueUpdate

```java
void requestAttributeValueUpdate(ObjectInstanceHandle, AttributeHandleSet, byte[])
    throws AttributeNotDefined, ObjectInstanceNotKnown, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

```java
void requestAttributeValueUpdate(ObjectClassHandle, AttributeHandleSet, byte[])
    throws AttributeNotDefined, ObjectClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### requestAttributeValueUpdateWithRegions

```java
void requestAttributeValueUpdateWithRegions(ObjectClassHandle, AttributeSetRegionSetPairList, byte[])
    throws InvalidRegionContext, RegionNotCreatedByThisFederate, InvalidRegion, AttributeNotDefined, ObjectClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### requestFederationRestore

```java
void requestFederationRestore(String)
    throws SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### requestFederationSave

```java
void requestFederationSave(String)
    throws SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

```java
void requestFederationSave(String, LogicalTime)
    throws LogicalTimeAlreadyPassed, InvalidLogicalTime, FederateUnableToUseTime, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### requestInteractionTransportationTypeChange

```java
void requestInteractionTransportationTypeChange(InteractionClassHandle, TransportationTypeHandle)
    throws InteractionClassAlreadyBeingChanged, InteractionClassNotPublished, InteractionClassNotDefined, InvalidTransportationType, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### reserveMultipleObjectInstanceName

```java
void reserveMultipleObjectInstanceName(Set<String>)
    throws IllegalName, NameSetWasEmpty, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### reserveObjectInstanceName

```java
void reserveObjectInstanceName(String)
    throws IllegalName, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### resignFederationExecution

```java
void resignFederationExecution(ResignAction)
    throws InvalidResignAction, OwnershipAcquisitionPending, FederateOwnsAttributes, FederateNotExecutionMember, NotConnected, CallNotAllowedFromWithinCallback, RTIinternalError;
```

### retract

```java
void retract(MessageRetractionHandle)
    throws MessageCanNoLongerBeRetracted, InvalidMessageRetractionHandle, TimeRegulationIsNotEnabled, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### sendInteraction

```java
void sendInteraction(InteractionClassHandle, ParameterHandleValueMap, byte[])
    throws InteractionClassNotPublished, InteractionParameterNotDefined, InteractionClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

```java
MessageRetractionReturn sendInteraction(InteractionClassHandle, ParameterHandleValueMap, byte[], LogicalTime)
    throws InvalidLogicalTime, InteractionClassNotPublished, InteractionParameterNotDefined, InteractionClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### sendInteractionWithRegions

```java
void sendInteractionWithRegions(InteractionClassHandle, ParameterHandleValueMap, RegionHandleSet, byte[])
    throws InvalidRegionContext, RegionNotCreatedByThisFederate, InvalidRegion, InteractionClassNotPublished, InteractionParameterNotDefined, InteractionClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

```java
MessageRetractionReturn sendInteractionWithRegions(InteractionClassHandle, ParameterHandleValueMap, RegionHandleSet, byte[], LogicalTime)
    throws InvalidLogicalTime, InvalidRegionContext, RegionNotCreatedByThisFederate, InvalidRegion, InteractionClassNotPublished, InteractionParameterNotDefined, InteractionClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### setAutomaticResignDirective

```java
void setAutomaticResignDirective(ResignAction)
    throws InvalidResignAction, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### setRangeBounds

```java
void setRangeBounds(RegionHandle, DimensionHandle, RangeBounds)
    throws InvalidRangeBound, RegionDoesNotContainSpecifiedDimension, RegionNotCreatedByThisFederate, InvalidRegion, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### subscribeInteractionClass

```java
void subscribeInteractionClass(InteractionClassHandle)
    throws FederateServiceInvocationsAreBeingReportedViaMOM, InteractionClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### subscribeInteractionClassPassively

```java
void subscribeInteractionClassPassively(InteractionClassHandle)
    throws FederateServiceInvocationsAreBeingReportedViaMOM, InteractionClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### subscribeInteractionClassPassivelyWithRegions

```java
void subscribeInteractionClassPassivelyWithRegions(InteractionClassHandle, RegionHandleSet)
    throws FederateServiceInvocationsAreBeingReportedViaMOM, InvalidRegionContext, RegionNotCreatedByThisFederate, InvalidRegion, InteractionClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### subscribeInteractionClassWithRegions

```java
void subscribeInteractionClassWithRegions(InteractionClassHandle, RegionHandleSet)
    throws FederateServiceInvocationsAreBeingReportedViaMOM, InvalidRegionContext, RegionNotCreatedByThisFederate, InvalidRegion, InteractionClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### subscribeObjectClassAttributes

```java
void subscribeObjectClassAttributes(ObjectClassHandle, AttributeHandleSet)
    throws AttributeNotDefined, ObjectClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

```java
void subscribeObjectClassAttributes(ObjectClassHandle, AttributeHandleSet, String)
    throws AttributeNotDefined, ObjectClassNotDefined, InvalidUpdateRateDesignator, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### subscribeObjectClassAttributesPassively

```java
void subscribeObjectClassAttributesPassively(ObjectClassHandle, AttributeHandleSet)
    throws AttributeNotDefined, ObjectClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

```java
void subscribeObjectClassAttributesPassively(ObjectClassHandle, AttributeHandleSet, String)
    throws AttributeNotDefined, ObjectClassNotDefined, InvalidUpdateRateDesignator, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### subscribeObjectClassAttributesPassivelyWithRegions

```java
void subscribeObjectClassAttributesPassivelyWithRegions(ObjectClassHandle, AttributeSetRegionSetPairList)
    throws InvalidRegionContext, RegionNotCreatedByThisFederate, InvalidRegion, AttributeNotDefined, ObjectClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

```java
void subscribeObjectClassAttributesPassivelyWithRegions(ObjectClassHandle, AttributeSetRegionSetPairList, String)
    throws InvalidRegionContext, RegionNotCreatedByThisFederate, InvalidRegion, AttributeNotDefined, ObjectClassNotDefined, InvalidUpdateRateDesignator, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### subscribeObjectClassAttributesWithRegions

```java
void subscribeObjectClassAttributesWithRegions(ObjectClassHandle, AttributeSetRegionSetPairList)
    throws InvalidRegionContext, RegionNotCreatedByThisFederate, InvalidRegion, AttributeNotDefined, ObjectClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

```java
void subscribeObjectClassAttributesWithRegions(ObjectClassHandle, AttributeSetRegionSetPairList, String)
    throws InvalidRegionContext, RegionNotCreatedByThisFederate, InvalidRegion, AttributeNotDefined, ObjectClassNotDefined, InvalidUpdateRateDesignator, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### synchronizationPointAchieved

```java
void synchronizationPointAchieved(String)
    throws SynchronizationPointLabelNotAnnounced, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

```java
void synchronizationPointAchieved(String, boolean)
    throws SynchronizationPointLabelNotAnnounced, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### timeAdvanceRequest

```java
void timeAdvanceRequest(LogicalTime)
    throws LogicalTimeAlreadyPassed, InvalidLogicalTime, InTimeAdvancingState, RequestForTimeRegulationPending, RequestForTimeConstrainedPending, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### timeAdvanceRequestAvailable

```java
void timeAdvanceRequestAvailable(LogicalTime)
    throws LogicalTimeAlreadyPassed, InvalidLogicalTime, InTimeAdvancingState, RequestForTimeRegulationPending, RequestForTimeConstrainedPending, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### unassociateRegionsForUpdates

```java
void unassociateRegionsForUpdates(ObjectInstanceHandle, AttributeSetRegionSetPairList)
    throws RegionNotCreatedByThisFederate, InvalidRegion, AttributeNotDefined, ObjectInstanceNotKnown, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### unconditionalAttributeOwnershipDivestiture

```java
void unconditionalAttributeOwnershipDivestiture(ObjectInstanceHandle, AttributeHandleSet)
    throws AttributeNotOwned, AttributeNotDefined, ObjectInstanceNotKnown, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### unpublishInteractionClass

```java
void unpublishInteractionClass(InteractionClassHandle)
    throws InteractionClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### unpublishObjectClass

```java
void unpublishObjectClass(ObjectClassHandle)
    throws OwnershipAcquisitionPending, ObjectClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### unpublishObjectClassAttributes

```java
void unpublishObjectClassAttributes(ObjectClassHandle, AttributeHandleSet)
    throws OwnershipAcquisitionPending, AttributeNotDefined, ObjectClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### unsubscribeInteractionClass

```java
void unsubscribeInteractionClass(InteractionClassHandle)
    throws InteractionClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### unsubscribeInteractionClassWithRegions

```java
void unsubscribeInteractionClassWithRegions(InteractionClassHandle, RegionHandleSet)
    throws RegionNotCreatedByThisFederate, InvalidRegion, InteractionClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### unsubscribeObjectClass

```java
void unsubscribeObjectClass(ObjectClassHandle)
    throws ObjectClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### unsubscribeObjectClassAttributes

```java
void unsubscribeObjectClassAttributes(ObjectClassHandle, AttributeHandleSet)
    throws AttributeNotDefined, ObjectClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### unsubscribeObjectClassAttributesWithRegions

```java
void unsubscribeObjectClassAttributesWithRegions(ObjectClassHandle, AttributeSetRegionSetPairList)
    throws RegionNotCreatedByThisFederate, InvalidRegion, AttributeNotDefined, ObjectClassNotDefined, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

### updateAttributeValues

```java
void updateAttributeValues(ObjectInstanceHandle, AttributeHandleValueMap, byte[])
    throws AttributeNotOwned, AttributeNotDefined, ObjectInstanceNotKnown, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

```java
MessageRetractionReturn updateAttributeValues(ObjectInstanceHandle, AttributeHandleValueMap, byte[], LogicalTime)
    throws InvalidLogicalTime, AttributeNotOwned, AttributeNotDefined, ObjectInstanceNotKnown, SaveInProgress, RestoreInProgress, FederateNotExecutionMember, NotConnected, RTIinternalError;
```

## FederateAmbassador

### announceSynchronizationPoint

```java
void announceSynchronizationPoint(String, byte[])
    throws FederateInternalError;
```

### attributeIsNotOwned

```java
void attributeIsNotOwned(ObjectInstanceHandle, AttributeHandle)
    throws FederateInternalError;
```

### attributeIsOwnedByRTI

```java
void attributeIsOwnedByRTI(ObjectInstanceHandle, AttributeHandle)
    throws FederateInternalError;
```

### attributeOwnershipAcquisitionNotification

```java
void attributeOwnershipAcquisitionNotification(ObjectInstanceHandle, AttributeHandleSet, byte[])
    throws FederateInternalError;
```

### attributeOwnershipUnavailable

```java
void attributeOwnershipUnavailable(ObjectInstanceHandle, AttributeHandleSet)
    throws FederateInternalError;
```

### attributesInScope

```java
void attributesInScope(ObjectInstanceHandle, AttributeHandleSet)
    throws FederateInternalError;
```

### attributesOutOfScope

```java
void attributesOutOfScope(ObjectInstanceHandle, AttributeHandleSet)
    throws FederateInternalError;
```

### confirmAttributeOwnershipAcquisitionCancellation

```java
void confirmAttributeOwnershipAcquisitionCancellation(ObjectInstanceHandle, AttributeHandleSet)
    throws FederateInternalError;
```

### confirmAttributeTransportationTypeChange

```java
void confirmAttributeTransportationTypeChange(ObjectInstanceHandle, AttributeHandleSet, TransportationTypeHandle)
    throws FederateInternalError;
```

### confirmInteractionTransportationTypeChange

```java
void confirmInteractionTransportationTypeChange(InteractionClassHandle, TransportationTypeHandle)
    throws FederateInternalError;
```

### connectionLost

```java
void connectionLost(String)
    throws FederateInternalError;
```

### discoverObjectInstance

```java
void discoverObjectInstance(ObjectInstanceHandle, ObjectClassHandle, String)
    throws FederateInternalError;
```

```java
void discoverObjectInstance(ObjectInstanceHandle, ObjectClassHandle, String, FederateHandle)
    throws FederateInternalError;
```

### federationNotRestored

```java
void federationNotRestored(RestoreFailureReason)
    throws FederateInternalError;
```

### federationNotSaved

```java
void federationNotSaved(SaveFailureReason)
    throws FederateInternalError;
```

### federationRestoreBegun

```java
void federationRestoreBegun()
    throws FederateInternalError;
```

### federationRestored

```java
void federationRestored()
    throws FederateInternalError;
```

### federationRestoreStatusResponse

```java
void federationRestoreStatusResponse(FederateRestoreStatus[])
    throws FederateInternalError;
```

### federationSaved

```java
void federationSaved()
    throws FederateInternalError;
```

### federationSaveStatusResponse

```java
void federationSaveStatusResponse(FederateHandleSaveStatusPair[])
    throws FederateInternalError;
```

### federationSynchronized

```java
void federationSynchronized(String, FederateHandleSet)
    throws FederateInternalError;
```

### informAttributeOwnership

```java
void informAttributeOwnership(ObjectInstanceHandle, AttributeHandle, FederateHandle)
    throws FederateInternalError;
```

### initiateFederateRestore

```java
void initiateFederateRestore(String, String, FederateHandle)
    throws FederateInternalError;
```

### initiateFederateSave

```java
void initiateFederateSave(String)
    throws FederateInternalError;
```

```java
void initiateFederateSave(String, LogicalTime)
    throws FederateInternalError;
```

### multipleObjectInstanceNameReservationFailed

```java
void multipleObjectInstanceNameReservationFailed(Set<String>)
    throws FederateInternalError;
```

### multipleObjectInstanceNameReservationSucceeded

```java
void multipleObjectInstanceNameReservationSucceeded(Set<String>)
    throws FederateInternalError;
```

### objectInstanceNameReservationFailed

```java
void objectInstanceNameReservationFailed(String)
    throws FederateInternalError;
```

### objectInstanceNameReservationSucceeded

```java
void objectInstanceNameReservationSucceeded(String)
    throws FederateInternalError;
```

### provideAttributeValueUpdate

```java
void provideAttributeValueUpdate(ObjectInstanceHandle, AttributeHandleSet, byte[])
    throws FederateInternalError;
```

### receiveInteraction

```java
void receiveInteraction(InteractionClassHandle, ParameterHandleValueMap, byte[], OrderType, TransportationTypeHandle, FederateAmbassador$SupplementalReceiveInfo)
    throws FederateInternalError;
```

```java
void receiveInteraction(InteractionClassHandle, ParameterHandleValueMap, byte[], OrderType, TransportationTypeHandle, LogicalTime, OrderType, FederateAmbassador$SupplementalReceiveInfo)
    throws FederateInternalError;
```

```java
void receiveInteraction(InteractionClassHandle, ParameterHandleValueMap, byte[], OrderType, TransportationTypeHandle, LogicalTime, OrderType, MessageRetractionHandle, FederateAmbassador$SupplementalReceiveInfo)
    throws FederateInternalError;
```

### reflectAttributeValues

```java
void reflectAttributeValues(ObjectInstanceHandle, AttributeHandleValueMap, byte[], OrderType, TransportationTypeHandle, FederateAmbassador$SupplementalReflectInfo)
    throws FederateInternalError;
```

```java
void reflectAttributeValues(ObjectInstanceHandle, AttributeHandleValueMap, byte[], OrderType, TransportationTypeHandle, LogicalTime, OrderType, FederateAmbassador$SupplementalReflectInfo)
    throws FederateInternalError;
```

```java
void reflectAttributeValues(ObjectInstanceHandle, AttributeHandleValueMap, byte[], OrderType, TransportationTypeHandle, LogicalTime, OrderType, MessageRetractionHandle, FederateAmbassador$SupplementalReflectInfo)
    throws FederateInternalError;
```

### removeObjectInstance

```java
void removeObjectInstance(ObjectInstanceHandle, byte[], OrderType, FederateAmbassador$SupplementalRemoveInfo)
    throws FederateInternalError;
```

```java
void removeObjectInstance(ObjectInstanceHandle, byte[], OrderType, LogicalTime, OrderType, FederateAmbassador$SupplementalRemoveInfo)
    throws FederateInternalError;
```

```java
void removeObjectInstance(ObjectInstanceHandle, byte[], OrderType, LogicalTime, OrderType, MessageRetractionHandle, FederateAmbassador$SupplementalRemoveInfo)
    throws FederateInternalError;
```

### reportAttributeTransportationType

```java
void reportAttributeTransportationType(ObjectInstanceHandle, AttributeHandle, TransportationTypeHandle)
    throws FederateInternalError;
```

### reportFederationExecutions

```java
void reportFederationExecutions(FederationExecutionInformationSet)
    throws FederateInternalError;
```

### reportInteractionTransportationType

```java
void reportInteractionTransportationType(FederateHandle, InteractionClassHandle, TransportationTypeHandle)
    throws FederateInternalError;
```

### requestAttributeOwnershipAssumption

```java
void requestAttributeOwnershipAssumption(ObjectInstanceHandle, AttributeHandleSet, byte[])
    throws FederateInternalError;
```

### requestAttributeOwnershipRelease

```java
void requestAttributeOwnershipRelease(ObjectInstanceHandle, AttributeHandleSet, byte[])
    throws FederateInternalError;
```

### requestDivestitureConfirmation

```java
void requestDivestitureConfirmation(ObjectInstanceHandle, AttributeHandleSet)
    throws FederateInternalError;
```

### requestFederationRestoreFailed

```java
void requestFederationRestoreFailed(String)
    throws FederateInternalError;
```

### requestFederationRestoreSucceeded

```java
void requestFederationRestoreSucceeded(String)
    throws FederateInternalError;
```

### requestRetraction

```java
void requestRetraction(MessageRetractionHandle)
    throws FederateInternalError;
```

### startRegistrationForObjectClass

```java
void startRegistrationForObjectClass(ObjectClassHandle)
    throws FederateInternalError;
```

### stopRegistrationForObjectClass

```java
void stopRegistrationForObjectClass(ObjectClassHandle)
    throws FederateInternalError;
```

### synchronizationPointRegistrationFailed

```java
void synchronizationPointRegistrationFailed(String, SynchronizationPointFailureReason)
    throws FederateInternalError;
```

### synchronizationPointRegistrationSucceeded

```java
void synchronizationPointRegistrationSucceeded(String)
    throws FederateInternalError;
```

### timeAdvanceGrant

```java
void timeAdvanceGrant(LogicalTime)
    throws FederateInternalError;
```

### timeConstrainedEnabled

```java
void timeConstrainedEnabled(LogicalTime)
    throws FederateInternalError;
```

### timeRegulationEnabled

```java
void timeRegulationEnabled(LogicalTime)
    throws FederateInternalError;
```

### turnInteractionsOff

```java
void turnInteractionsOff(InteractionClassHandle)
    throws FederateInternalError;
```

### turnInteractionsOn

```java
void turnInteractionsOn(InteractionClassHandle)
    throws FederateInternalError;
```

### turnUpdatesOffForObjectInstance

```java
void turnUpdatesOffForObjectInstance(ObjectInstanceHandle, AttributeHandleSet)
    throws FederateInternalError;
```

### turnUpdatesOnForObjectInstance

```java
void turnUpdatesOnForObjectInstance(ObjectInstanceHandle, AttributeHandleSet)
    throws FederateInternalError;
```

```java
void turnUpdatesOnForObjectInstance(ObjectInstanceHandle, AttributeHandleSet, String)
    throws FederateInternalError;
```
