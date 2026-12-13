# Python API

The async API starts with [RtiConnection](#rticonnection). The methods of [Federate](#federate) include the public methods inherited from FederateServices. The [synchronous ambassador](#rti1516eambassador) uses a separate call style. Signatures below show declarations in [the 1.0.0 source](https://github.com/cbchoi/gorti/tree/1.0.0/pysdk/rti1516e), including implicit self and cls parameters. For class and parameter references use FOM names or integer handles.

```python
from rti1516e.connection import FederationSpec, RtiConnection

async def source(url, fom):
    spec = FederationSpec(name="queue", fom_modules=[fom])
    async with RtiConnection.connect(url) as conn:
        async with conn.join_federation(spec, federate_name="source") as fed:
            await fed.publish_interaction_class("HLAinteractionRoot.Job")
```

Pass a FOM file path as in the [queue example](model-integration.md). Publish before calling [send_interaction](#send_interaction); omit the timestamp for receive order. The context managers resign and close the connection.

## RtiConnection

### close

```python
async def close(self) -> None
```

### connect

```python
def connect(cls, url: str, *, options: dict[str, Any] | None=None, ca_cert: bytes | None=None, client_cert: bytes | None=None, client_key: bytes | None=None, bearer_token: str | None=None) -> Self
```

### create_federation

```python
async def create_federation(self, spec: FederationSpec, *, exist_ok: bool=False, logical_time_implementation_name: str | None=None) -> None
```

### destroy_federation

```python
async def destroy_federation(self, federation_name: str) -> None
```

### join_federation

```python
def join_federation(self, spec: FederationSpec, *, federate_name: str, federate_type: str='') -> _FederateContextManager
```

### recover_commit_unknown

```python
async def recover_commit_unknown(self) -> None
```

### transport

```python
def transport(self) -> Any
```

## Federate

### callback_invocation_entry_supported

```python
def callback_invocation_entry_supported(self) -> bool
```

### change_attribute_order_type

```python
async def change_attribute_order_type(self, object_handle: int, attribute_handles: list[int], order_type: int) -> None
```

### change_attribute_transportation_type

```python
async def change_attribute_transportation_type(self, object_handle: _ObjectInstanceRef, attribute_handles: _AttributeRefList, transport: int) -> None
```

### change_interaction_order_type

```python
async def change_interaction_order_type(self, interaction_class_handle: int, order_type: int) -> None
```

### change_interaction_transportation_type

```python
async def change_interaction_transportation_type(self, interaction_class_handle: _InteractionClassRef, transport: int) -> None
```

### ddm

```python
def ddm(self) -> Any
```

### delete_object_instance

```python
async def delete_object_instance(self, object_handle: _ObjectInstanceRef, tag: bytes=b'', timestamp: float | None=None, *, retraction_handle: int=0) -> None
```

### disable_asynchronous_delivery

```python
async def disable_asynchronous_delivery(self) -> None
```

### disable_time_constrained

```python
async def disable_time_constrained(self) -> None
```

### disable_time_regulation

```python
async def disable_time_regulation(self) -> None
```

### dispatch_event

```python
async def dispatch_event(self, event: Any, callback: Any) -> Any
```

### enable_asynchronous_delivery

```python
async def enable_asynchronous_delivery(self) -> None
```

### enable_ownership_callback_receipts

```python
async def enable_ownership_callback_receipts(self) -> None
```

### enable_time_constrained

```python
async def enable_time_constrained(self) -> None
```

### enable_time_regulation

```python
async def enable_time_regulation(self, lookahead: float) -> None
```

### events

```python
def events(self) -> AsyncIterator[Any]
```

### flush_callback_invocation_reports

```python
async def flush_callback_invocation_reports(self) -> None
```

### flush_ownership_callback_receipts

```python
async def flush_ownership_callback_receipts(self) -> None
```

### flush_queue_request

```python
async def flush_queue_request(self, time: float) -> None
```

### get_automatic_resign_directive

```python
async def get_automatic_resign_directive(self) -> int
```

### get_federate_handle

```python
async def get_federate_handle(self, name: str) -> int
```

### get_federate_name

```python
async def get_federate_name(self, handle: int) -> str
```

### local_delete_object_instance

```python
async def local_delete_object_instance(self, object_handle: _ObjectInstanceRef) -> None
```

### logical_time_implementation_name

```python
def logical_time_implementation_name(self) -> str
```

### modify_lookahead

```python
async def modify_lookahead(self, lookahead: float) -> None
```

### mom

```python
def mom(self) -> Any
```

### next_message_request

```python
async def next_message_request(self, time: float) -> None
```

### next_message_request_available

```python
async def next_message_request_available(self, time: float) -> None
```

### next_retraction_handle

```python
def next_retraction_handle(self) -> int | None
```

### ownership

```python
def ownership(self) -> Any
```

### publish_interaction_class

```python
async def publish_interaction_class(self, class_name: _InteractionClassRef) -> None
```

### publish_object_class

```python
async def publish_object_class(self, class_name: _ObjectClassRef, *, attributes: _AttributeRefList) -> None
```

### query_attribute_transportation_type

```python
async def query_attribute_transportation_type(self, object_handle: int, attribute_handle: int) -> int
```

### query_galt

```python
async def query_galt(self) -> tuple[int | float, bool]
```

### query_interaction_transportation_type

```python
async def query_interaction_transportation_type(self, target_federate_handle: int, class_handle: int) -> int
```

### query_lbts

```python
async def query_lbts(self) -> tuple[float, bool]
```

### query_lits

```python
async def query_lits(self) -> tuple[int | float, bool]
```

### query_logical_time

```python
async def query_logical_time(self) -> int | float
```

### query_lookahead

```python
async def query_lookahead(self) -> int | float
```

### refresh_fom

```python
async def refresh_fom(self) -> None
```

### register_object_instance

```python
async def register_object_instance(self, class_name: _ObjectClassRef, *, instance_name: str | None=None) -> int
```

### report_callback_invocation

```python
async def report_callback_invocation(self, callback_receipt: bytes, success: bool, exception: str='', *, invocation_entry: bool=False) -> None
```

### report_ownership_callback_invocation

```python
async def report_ownership_callback_invocation(self, event: Any) -> None
```

### request_attribute_transportation_type_change

```python
async def request_attribute_transportation_type_change(self, object_handle: int, attribute_handles: list[int], transport_type: int) -> None
```

### request_attribute_value_update

```python
async def request_attribute_value_update(self, object_handle: _ObjectInstanceRef, attribute_handles: _AttributeRefList, tag: bytes=b'') -> None
```

### request_class_attribute_value_update

```python
async def request_class_attribute_value_update(self, object_class_handle: _ObjectClassRef, attribute_handles: _AttributeRefList, tag: bytes=b'') -> None
```

### request_interaction_transportation_type_change

```python
async def request_interaction_transportation_type_change(self, class_handle: int, transport_type: int) -> None
```

### reservation

```python
def reservation(self) -> Any
```

### retract

```python
async def retract(self, retraction_handle: int) -> None
```

### retry_ownership_callbacks

```python
async def retry_ownership_callbacks(self) -> None
```

### savepoint

```python
def savepoint(self) -> Any
```

### send_interaction

```python
async def send_interaction(self, class_name: _InteractionClassRef, parameters: _ParameterValueDict, *, timestamp: float | None=None, tag: bytes=b'', retraction_handle: int=0) -> None
```

### set_advisory_switch

```python
async def set_advisory_switch(self, switch_kind: int, enabled: bool) -> None
```

### set_automatic_resign_directive

```python
async def set_automatic_resign_directive(self, action: int | str) -> None
```

### set_event_sink

```python
async def set_event_sink(self, sink: Callable[[Any], object] | None) -> bool
```

### subscribe_interaction_class

```python
async def subscribe_interaction_class(self, class_name: _InteractionClassRef, *, active: bool=True) -> None
```

### subscribe_object_class

```python
async def subscribe_object_class(self, class_name: _ObjectClassRef, *, attributes: _AttributeRefList, active: bool=True, update_rate_designator: str='') -> None
```

### support

```python
def support(self) -> Any
```

### sync

```python
def sync(self) -> Any
```

### time_advance_request

```python
async def time_advance_request(self, time: float) -> None
```

### time_advance_request_available

```python
async def time_advance_request_available(self, time: float) -> None
```

### unpublish_interaction_class

```python
async def unpublish_interaction_class(self, class_handle: int | str) -> None
```

### unpublish_object_class

```python
async def unpublish_object_class(self, class_handle: int | str, *, attributes: list[int | str] | None=None) -> None
```

### unsubscribe_interaction_class

```python
async def unsubscribe_interaction_class(self, class_handle: int | str) -> None
```

### unsubscribe_object_class

```python
async def unsubscribe_object_class(self, class_handle: int | str, *, attributes: list[int | str] | None=None) -> None
```

### update_attributes

```python
async def update_attributes(self, object_handle: _ObjectInstanceRef, values: _AttributeValueDict, *, timestamp: float | None=None, tag: bytes=b'', retraction_handle: int=0) -> None
```

## Rti1516eAmbassador

### abortFederationRestore

```python
def abortFederationRestore(self) -> None
```

### abortFederationSave

```python
def abortFederationSave(self) -> None
```

### announceSynchronizationPoint

```python
def announceSynchronizationPoint(self, label: str, tag: bytes) -> None
```

### associateRegionsForUpdates

```python
def associateRegionsForUpdates(self, object_handle: ObjectInstanceRef, attributes_and_regions: dict[int | str | AttributeHandle, list[int | RegionHandle]]) -> None
```

### attributeOwnershipAcquisition

```python
def attributeOwnershipAcquisition(self, object_handle: ObjectInstanceRef, attribute_handles: AttributeRefList, tag: bytes=b'') -> None
```

### attributeOwnershipAcquisitionIfAvailable

```python
def attributeOwnershipAcquisitionIfAvailable(self, object_handle: ObjectInstanceRef, attribute_handles: AttributeRefList, tag: bytes=b'') -> None
```

### attributeOwnershipAcquisitionNotification

```python
def attributeOwnershipAcquisitionNotification(self, object_handle: int, attribute_handles: tuple[int, ...], owning_federate: int) -> None
```

### attributeOwnershipAcquisitionNotificationWithTag

```python
def attributeOwnershipAcquisitionNotificationWithTag(self, object_handle: int, attribute_handles: tuple[int, ...], owning_federate: int, tag: bytes) -> None
```

### attributeOwnershipDivestitureIfWanted

```python
def attributeOwnershipDivestitureIfWanted(self, object_handle: ObjectInstanceRef, attribute_handles: AttributeRefList) -> tuple[int, ...]
```

### attributeOwnershipReleaseDenied

```python
def attributeOwnershipReleaseDenied(self, object_handle: int, attribute_handles: list[int]) -> None
```

### attributeOwnershipUnavailable

```python
def attributeOwnershipUnavailable(self, object_handle: int, attribute_handles: tuple[int, ...]) -> None
```

### attributesInScope

```python
def attributesInScope(self, object_handle: int, attribute_handles: tuple[int, ...]) -> None
```

### attributesOutOfScope

```python
def attributesOutOfScope(self, object_handle: int, attribute_handles: tuple[int, ...]) -> None
```

### cancelAttributeOwnershipAcquisition

```python
def cancelAttributeOwnershipAcquisition(self, object_handle: ObjectInstanceRef, attribute_handles: AttributeRefList) -> None
```

### cancelNegotiatedAttributeOwnershipDivestiture

```python
def cancelNegotiatedAttributeOwnershipDivestiture(self, object_handle: ObjectInstanceRef, attribute_handles: AttributeRefList) -> None
```

### changeAttributeOrderType

```python
def changeAttributeOrderType(self, object_handle: int, attribute_handles: list[int], order_type: int) -> None
```

### changeAttributeTransportationType

```python
def changeAttributeTransportationType(self, object_handle: ObjectInstanceRef, attribute_handles: AttributeRefList, transport: int) -> None
```

### changeInteractionOrderType

```python
def changeInteractionOrderType(self, class_handle: int, order_type: int) -> None
```

### changeInteractionTransportationType

```python
def changeInteractionTransportationType(self, interaction_class_handle: InteractionClassRef, transport: int) -> None
```

### commitRegionModifications

```python
def commitRegionModifications(self, region_handles: RegionRefList) -> None
```

### confirmAttributeOwnershipAcquisitionCancellation

```python
def confirmAttributeOwnershipAcquisitionCancellation(self, object_handle: int, attribute_handles: tuple[int, ...]) -> None
```

### confirmAttributeTransportationTypeChange

```python
def confirmAttributeTransportationTypeChange(self, object_handle: int, attributes: Collection[int], transport_type: int) -> None
```

### confirmDivestiture

```python
def confirmDivestiture(self, object_handle: ObjectInstanceRef, attribute_handles: AttributeRefList, tag: bytes=b'') -> None
```

### confirmInteractionTransportationTypeChange

```python
def confirmInteractionTransportationTypeChange(self, class_handle: int, transport_type: int) -> None
```

### connect

```python
def connect(self, callback_target: Rti1516eAmbassador, url: str, *, callback_model: CallbackModel | str=HLA_IMMEDIATE) -> None
```

### createFederationExecution

```python
def createFederationExecution(self, name: str, fom_modules: list[str], *, logical_time_implementation_name: str='', mim_module: MIMInput | None=None) -> None
```

### createRegion

```python
def createRegion(self, routing_space_handle: int, dimension_handles: DimensionRefList) -> RegionHandle
```

### deleteObjectInstance

```python
def deleteObjectInstance(self, object_handle: ObjectInstanceRef, tag: bytes=b'', timestamp: float | None=None) -> None
```

### deleteRegion

```python
def deleteRegion(self, region_handle: RegionRef) -> None
```

### destroyFederationExecution

```python
def destroyFederationExecution(self, name: str) -> None
```

### disableAsynchronousDelivery

```python
def disableAsynchronousDelivery(self) -> None
```

### disableAttributeRelevanceAdvisorySwitch

```python
def disableAttributeRelevanceAdvisorySwitch(self) -> None
```

### disableAttributeScopeAdvisorySwitch

```python
def disableAttributeScopeAdvisorySwitch(self) -> None
```

### disableCallbacks

```python
def disableCallbacks(self) -> None
```

### disableInteractionRelevanceAdvisorySwitch

```python
def disableInteractionRelevanceAdvisorySwitch(self) -> None
```

### disableObjectClassRelevanceAdvisorySwitch

```python
def disableObjectClassRelevanceAdvisorySwitch(self) -> None
```

### disableTimeConstrained

```python
def disableTimeConstrained(self) -> None
```

### disableTimeRegulation

```python
def disableTimeRegulation(self) -> None
```

### disconnect

```python
def disconnect(self) -> None
```

### discoverObjectInstance

```python
def discoverObjectInstance(self, object_handle: int, class_name: str, instance_name: str, object_class: ObjectClassHandle | None=None) -> None
```

### enableAsynchronousDelivery

```python
def enableAsynchronousDelivery(self) -> None
```

### enableAttributeRelevanceAdvisorySwitch

```python
def enableAttributeRelevanceAdvisorySwitch(self) -> None
```

### enableAttributeScopeAdvisorySwitch

```python
def enableAttributeScopeAdvisorySwitch(self) -> None
```

### enableCallbacks

```python
def enableCallbacks(self) -> None
```

### enableInteractionRelevanceAdvisorySwitch

```python
def enableInteractionRelevanceAdvisorySwitch(self) -> None
```

### enableObjectClassRelevanceAdvisorySwitch

```python
def enableObjectClassRelevanceAdvisorySwitch(self) -> None
```

### enableOwnershipCallbackReceipts

```python
def enableOwnershipCallbackReceipts(self) -> None
```

### enableTimeConstrained

```python
def enableTimeConstrained(self) -> None
```

### enableTimeRegulation

```python
def enableTimeRegulation(self, lookahead: float) -> None
```

### enumerateMomInstances

```python
def enumerateMomInstances(self) -> Any
```

### evokeCallback

```python
def evokeCallback(self, approx_min_time: float=0.0, approx_max_time: float | None=None) -> bool
```

### evokeMultipleCallbacks

```python
def evokeMultipleCallbacks(self, approx_min_time: float=0.0, approx_max_time: float | None=None) -> bool
```

### federateRestoreComplete

```python
def federateRestoreComplete(self) -> None
```

### federateRestoreNotComplete

```python
def federateRestoreNotComplete(self) -> None
```

### federateSaveBegun

```python
def federateSaveBegun(self) -> None
```

### federateSaveComplete

```python
def federateSaveComplete(self) -> None
```

### federateSaveNotComplete

```python
def federateSaveNotComplete(self) -> None
```

### federationHalted

```python
def federationHalted(self, cause: str, stalled_federate_handle: int) -> None
```

### federationNotRestored

```python
def federationNotRestored(self, label: str) -> None
```

### federationNotSaved

```python
def federationNotSaved(self, label: str) -> None
```

### federationRestoreBegun

```python
def federationRestoreBegun(self) -> None
```

### federationRestored

```python
def federationRestored(self, label: str) -> None
```

### federationRestoreStatusResponse

```python
def federationRestoreStatusResponse(self, statuses: tuple[FederateRestoreStatus, ...]) -> None
```

### federationSaved

```python
def federationSaved(self, label: str) -> None
```

### federationSaveStatusResponse

```python
def federationSaveStatusResponse(self, statuses: tuple[FederateSaveStatus, ...]) -> None
```

### federationSynchronized

```python
def federationSynchronized(self, label: str, failed_to_sync: tuple[int, ...]=()) -> None
```

### flushAsyncOperations

```python
def flushAsyncOperations(self) -> None
```

### flushQueueRequest

```python
def flushQueueRequest(self, time: float) -> None
```

### getAttributeHandle

```python
def getAttributeHandle(self, class_handle: ObjectClassRef, attribute_name: str) -> AttributeHandle
```

### getAttributeHandleSetFactory

```python
def getAttributeHandleSetFactory(self) -> AttributeHandleSetFactory
```

### getAttributeHandleValueMapFactory

```python
def getAttributeHandleValueMapFactory(self) -> AttributeHandleValueMapFactory
```

### getAttributeName

```python
def getAttributeName(self, class_handle: ObjectClassRef, attribute_handle: AttributeRef) -> str
```

### getAutomaticResignDirective

```python
def getAutomaticResignDirective(self) -> int
```

### getAvailableDimensionsForClassAttribute

```python
def getAvailableDimensionsForClassAttribute(self, class_handle: int, attribute_handle: int) -> DimensionHandleSet
```

### getAvailableDimensionsForInteractionClass

```python
def getAvailableDimensionsForInteractionClass(self, class_handle: int) -> DimensionHandleSet
```

### getDimensionHandle

```python
def getDimensionHandle(self, dimension_name: str) -> DimensionHandle
```

### getDimensionHandleSet

```python
def getDimensionHandleSet(self, region_handle: int) -> DimensionHandleSet
```

### getDimensionHandleSetFactory

```python
def getDimensionHandleSetFactory(self) -> DimensionHandleSetFactory
```

### getDimensionName

```python
def getDimensionName(self, dimension_handle: DimensionRef) -> str
```

### getDimensionUpperBound

```python
def getDimensionUpperBound(self, dimension_handle: DimensionRef) -> int
```

### getFederateHandle

```python
def getFederateHandle(self, name: str) -> FederateHandle
```

### getFederateHandleSetFactory

```python
def getFederateHandleSetFactory(self) -> FederateHandleSetFactory
```

### getFederateName

```python
def getFederateName(self, handle: int) -> str
```

### getInteractionClassHandle

```python
def getInteractionClassHandle(self, class_name: str) -> InteractionClassHandle
```

### getInteractionClassName

```python
def getInteractionClassName(self, class_handle: InteractionClassRef) -> str
```

### getKnownObjectClassHandle

```python
def getKnownObjectClassHandle(self, object_handle: ObjectInstanceRef) -> ObjectClassHandle
```

### getLogicalTimeImplementationName

```python
def getLogicalTimeImplementationName(self) -> str
```

### getObjectClassHandle

```python
def getObjectClassHandle(self, class_name: str) -> ObjectClassHandle
```

### getObjectClassName

```python
def getObjectClassName(self, class_handle: ObjectClassRef) -> str
```

### getObjectInstanceHandle

```python
def getObjectInstanceHandle(self, object_name: str) -> ObjectInstanceHandle
```

### getObjectInstanceName

```python
def getObjectInstanceName(self, object_handle: ObjectInstanceRef) -> str
```

### getOrderName

```python
def getOrderName(self, order_type: int) -> str
```

### getOrderType

```python
def getOrderType(self, order_name: str) -> int
```

### getParameterHandle

```python
def getParameterHandle(self, class_handle: InteractionClassRef, parameter_name: str) -> ParameterHandle
```

### getParameterHandleValueMapFactory

```python
def getParameterHandleValueMapFactory(self) -> ParameterHandleValueMapFactory
```

### getParameterName

```python
def getParameterName(self, class_handle: InteractionClassRef, parameter_handle: ParameterRef) -> str
```

### getRangeBounds

```python
def getRangeBounds(self, region_handle: int, dimension_handle: int) -> tuple[int, int] | None
```

### getRegionHandleSetFactory

```python
def getRegionHandleSetFactory(self) -> RegionHandleSetFactory
```

### getTransportationName

```python
def getTransportationName(self, transportation_type: int) -> str
```

### getTransportationType

```python
def getTransportationType(self, transportation_name: str) -> int
```

### getUpdateRateValue

```python
def getUpdateRateValue(self, designator: str) -> float
```

### getUpdateRateValueForAttribute

```python
def getUpdateRateValueForAttribute(self, object_handle: int, attribute_handle: int) -> float
```

### initiateFederateRestore

```python
def initiateFederateRestore(self, label: str, federate_handle: int, federate_name: str) -> None
```

### initiateFederateSave

```python
def initiateFederateSave(self, label: str, save_time: float | None) -> None
```

### isAttributeOwnedByFederate

```python
def isAttributeOwnedByFederate(self, object_handle: ObjectInstanceRef, attribute_handle: AttributeRef) -> bool
```

### joinFederationExecution

```python
def joinFederationExecution(self, federate_name: str, federation_name: str, additional_fom_modules: list[str] | None=None, *, federate_type: str='') -> None
```

### listFederationExecutions

```python
def listFederationExecutions(self) -> tuple[FederationExecutionInformation, ...]
```

### localDeleteObjectInstance

```python
def localDeleteObjectInstance(self, object_handle: ObjectInstanceRef) -> None
```

### modifyLookahead

```python
def modifyLookahead(self, lookahead: float) -> None
```

### multipleObjectInstanceNameReservationFailed

```python
def multipleObjectInstanceNameReservationFailed(self, requested_names: tuple[str, ...], colliding_names: tuple[str, ...]) -> None
```

### multipleObjectInstanceNameReservationSucceeded

```python
def multipleObjectInstanceNameReservationSucceeded(self, object_names: tuple[str, ...]) -> None
```

### negotiatedAttributeOwnershipDivestiture

```python
def negotiatedAttributeOwnershipDivestiture(self, object_handle: ObjectInstanceRef, attribute_handles: AttributeRefList, tag: bytes=b'', two_phase: bool=False) -> None
```

### nextMessageRequest

```python
def nextMessageRequest(self, time: float) -> None
```

### nextMessageRequestAvailable

```python
def nextMessageRequestAvailable(self, time: float) -> None
```

### normalizeFederateHandle

```python
def normalizeFederateHandle(self, handle: int) -> int
```

### normalizeServiceGroup

```python
def normalizeServiceGroup(self, group: int) -> int
```

### objectInstanceNameReservationFailed

```python
def objectInstanceNameReservationFailed(self, object_name: str) -> None
```

### objectInstanceNameReservationSucceeded

```python
def objectInstanceNameReservationSucceeded(self, object_name: str) -> None
```

### provideAttributeValueUpdate

```python
def provideAttributeValueUpdate(self, object_handle: int, attribute_handles: tuple[int, ...], tag: bytes) -> None
```

### publishInteractionClass

```python
def publishInteractionClass(self, class_name: InteractionClassRef) -> None
```

### publishObjectClassAttributes

```python
def publishObjectClassAttributes(self, class_name: ObjectClassRef, attributes: AttributeRefList) -> None
```

### queryAttributeOwnership

```python
def queryAttributeOwnership(self, object_handle: ObjectInstanceRef, attribute_handle: AttributeRef) -> tuple[int, bool]
```

### queryAttributeTransportationType

```python
def queryAttributeTransportationType(self, object_handle: int, attribute_handle: int) -> None
```

### queryFederateAttributes

```python
def queryFederateAttributes(self, federate_handle: FederateRef) -> Any
```

### queryFederationAttributes

```python
def queryFederationAttributes(self) -> Any
```

### queryFederationRestoreStatus

```python
def queryFederationRestoreStatus(self, label: str='') -> RestoreStatusResponse
```

### queryFederationSaveStatus

```python
def queryFederationSaveStatus(self, label: str='') -> SaveStatusResponse
```

### queryGALT

```python
def queryGALT(self) -> tuple[float, bool]
```

### queryInteractionTransportationType

```python
def queryInteractionTransportationType(self, federate_handle: int, class_handle: int) -> None
```

### queryLBTS

```python
def queryLBTS(self) -> tuple[float, bool]
```

### queryLITS

```python
def queryLITS(self) -> tuple[float, bool]
```

### queryLogicalTime

```python
def queryLogicalTime(self) -> int | float
```

### queryLookahead

```python
def queryLookahead(self) -> int | float
```

### receiveInteraction

```python
def receiveInteraction(self, class_name: str, parameters: dict[str, Any], timestamp: float | None, tag: bytes=b'', metadata: ObjectCallbackMetadata | None=None) -> None
```

### reflectAttributeValues

```python
def reflectAttributeValues(self, object_handle: int, values: dict[str, Any], timestamp: float | None, attribute_values: dict[AttributeHandle, bytes] | None=None, tag: bytes=b'', metadata: ObjectCallbackMetadata | None=None) -> None
```

### registerFederationSynchronizationPoint

```python
def registerFederationSynchronizationPoint(self, label: str, tag: bytes=b'', sync_set: FederateRefList | None=None) -> None
```

### registerObjectInstance

```python
def registerObjectInstance(self, class_name: ObjectClassRef, instance_name: str | None=None) -> ObjectInstanceHandle
```

### registerObjectInstanceWithRegions

```python
def registerObjectInstanceWithRegions(self, object_class_handle: ObjectClassRef, attributes_and_regions: dict[int | str | AttributeHandle, list[int | RegionHandle]], instance_name: str='') -> ObjectInstanceHandle
```

### releaseMultipleObjectInstanceName

```python
def releaseMultipleObjectInstanceName(self, names: list[str]) -> None
```

### releaseMultipleObjectInstanceNames

```python
def releaseMultipleObjectInstanceNames(self, names: list[str]) -> None
```

### releaseObjectInstanceName

```python
def releaseObjectInstanceName(self, object_name: str) -> None
```

### removeObjectInstance

```python
def removeObjectInstance(self, object_handle: int, tag: bytes, timestamp: float | None) -> None
```

### reportAttributeTransportationType

```python
def reportAttributeTransportationType(self, object_handle: int, attribute_handle: int, transport_type: int) -> None
```

### reportFederationExecutions

```python
def reportFederationExecutions(self, executions: tuple[FederationExecutionInformation, ...]) -> None
```

### reportInteractionTransportationType

```python
def reportInteractionTransportationType(self, federate_handle: int, class_handle: int, transport_type: int) -> None
```

### requestAttributeOwnershipAssumption

```python
def requestAttributeOwnershipAssumption(self, object_handle: int, attribute_handles: tuple[int, ...], divesting_federate: int, tag: bytes) -> None
```

### requestAttributeOwnershipRelease

```python
def requestAttributeOwnershipRelease(self, object_handle: int, attribute_handles: tuple[int, ...], tag: bytes) -> None
```

### requestAttributeTransportationTypeChange

```python
def requestAttributeTransportationTypeChange(self, object_handle: int, attributes: list[int], transport_type: int) -> None
```

### requestAttributeValueUpdate

```python
def requestAttributeValueUpdate(self, object_handle: ObjectInstanceRef, attribute_handles: AttributeRefList, tag: bytes=b'') -> None
```

### requestAttributeValueUpdateWithRegions

```python
def requestAttributeValueUpdateWithRegions(self, object_class_handle: ObjectClassRef, attribute_handles: AttributeRefList, region_handles: RegionRefList, tag: bytes=b'') -> None
```

### requestClassAttributeValueUpdate

```python
def requestClassAttributeValueUpdate(self, object_class_handle: ObjectClassRef, attribute_handles: AttributeRefList, tag: bytes=b'') -> None
```

### requestDivestitureConfirmation

```python
def requestDivestitureConfirmation(self, object_handle: int, attribute_handles: tuple[int, ...]) -> None
```

### requestFederationRestore

```python
def requestFederationRestore(self, label: str, *, saved_federation_generation: int | None=None) -> None
```

### requestFederationRestoreFailed

```python
def requestFederationRestoreFailed(self, label: str, reason: str) -> None
```

### requestFederationRestoreSucceeded

```python
def requestFederationRestoreSucceeded(self, label: str) -> None
```

### requestFederationSave

```python
def requestFederationSave(self, label: str, save_time: float | None=None) -> None
```

### requestInteractionTransportationTypeChange

```python
def requestInteractionTransportationTypeChange(self, class_handle: int, transport_type: int) -> None
```

### requestRetraction

```python
def requestRetraction(self, retraction_handle: MessageRetractionHandle, sender_federate: FederateHandle) -> None
```

### reserveMultipleObjectInstanceName

```python
def reserveMultipleObjectInstanceName(self, names: list[str]) -> None
```

### reserveMultipleObjectInstanceNames

```python
def reserveMultipleObjectInstanceNames(self, object_names: list[str]) -> None
```

### reserveObjectInstanceName

```python
def reserveObjectInstanceName(self, object_name: str) -> None
```

### resignFederationExecution

```python
def resignFederationExecution(self, action: str='UNCONDITIONALLY_DIVEST_ATTRIBUTES') -> None
```

### retract

```python
def retract(self, handle: int) -> None
```

### retryOwnershipCallbacks

```python
def retryOwnershipCallbacks(self) -> None
```

### sendInteraction

```python
def sendInteraction(self, class_name: InteractionClassRef, parameters: ParameterValueDict, timestamp: float | None=None) -> None
```

### sendInteractionAsync

```python
def sendInteractionAsync(self, class_name: InteractionClassRef, parameters: ParameterValueDict, timestamp: float | None=None) -> Future[None]
```

### sendInteractionWithRegions

```python
def sendInteractionWithRegions(self, interaction_class_handle: InteractionClassRef, parameters: dict[int | str | ParameterHandle, bytes] | ParameterHandleValueMap, region_handles: RegionRefList, timestamp: float | None=None) -> None
```

### setAsyncOperationLimit

```python
def setAsyncOperationLimit(self, limit: int) -> None
```

### setAutomaticResignDirective

```python
def setAutomaticResignDirective(self, action: int | str) -> None
```

### setDirectCallbackDelivery

```python
def setDirectCallbackDelivery(self, enabled: bool) -> None
```

### setRangeBounds

```python
def setRangeBounds(self, region_handle: RegionRef, dimension_handle: DimensionRef, lower_bound: int, upper_bound: int) -> None
```

### startRegistrationForObjectClass

```python
def startRegistrationForObjectClass(self, object_class_handle: ObjectClassHandle) -> None
```

### stopRegistrationForObjectClass

```python
def stopRegistrationForObjectClass(self, object_class_handle: ObjectClassHandle) -> None
```

### subscribeInteractionClass

```python
def subscribeInteractionClass(self, class_name: InteractionClassRef, active: bool=True) -> None
```

### subscribeInteractionClassWithRegions

```python
def subscribeInteractionClassWithRegions(self, interaction_class_handle: InteractionClassRef, region_handles: RegionRefList, active: bool=True) -> None
```

### subscribeObjectClassAttributes

```python
def subscribeObjectClassAttributes(self, class_name: ObjectClassRef, attributes: AttributeRefList, active: bool=True, updateRateDesignator: str='') -> None
```

### subscribeObjectClassAttributesWithRegions

```python
def subscribeObjectClassAttributesWithRegions(self, object_class_handle: ObjectClassRef, attribute_handles: AttributeRefList, region_handles: RegionRefList, active: bool=True, updateRateDesignator: str='') -> None
```

### synchronizationPointAchieved

```python
def synchronizationPointAchieved(self, label: str, successfully: bool=True) -> None
```

### synchronizationPointRegistrationFailed

```python
def synchronizationPointRegistrationFailed(self, label: str, reason: SynchronizationPointFailureReason | None) -> None
```

### synchronizationPointRegistrationSucceeded

```python
def synchronizationPointRegistrationSucceeded(self, label: str) -> None
```

### timeAdvanceGrant

```python
def timeAdvanceGrant(self, time: float) -> None
```

### timeAdvanceRequest

```python
def timeAdvanceRequest(self, time: float) -> None
```

### timeAdvanceRequestAsync

```python
def timeAdvanceRequestAsync(self, time: float) -> Future[Any]
```

### timeAdvanceRequestAvailable

```python
def timeAdvanceRequestAvailable(self, time: float) -> None
```

### timeConstrainedEnabled

```python
def timeConstrainedEnabled(self, time: float) -> None
```

### timeRegulationEnabled

```python
def timeRegulationEnabled(self, time: float) -> None
```

### turnInteractionsOff

```python
def turnInteractionsOff(self, interaction_class_handle: InteractionClassHandle) -> None
```

### turnInteractionsOn

```python
def turnInteractionsOn(self, interaction_class_handle: InteractionClassHandle) -> None
```

### turnUpdatesOffForObjectInstance

```python
def turnUpdatesOffForObjectInstance(self, object_handle: int, attribute_handles: Collection[int]) -> None
```

### turnUpdatesOnForObjectInstance

```python
def turnUpdatesOnForObjectInstance(self, object_handle: int, attribute_handles: list[int], update_rate_designator: str | None=None) -> None
```

### unassociateRegionsForUpdates

```python
def unassociateRegionsForUpdates(self, object_handle: ObjectInstanceRef, attributes_and_regions: dict[int | str | AttributeHandle, list[int | RegionHandle]] | None=None) -> None
```

### unconditionalAttributeOwnershipDivestiture

```python
def unconditionalAttributeOwnershipDivestiture(self, object_handle: ObjectInstanceRef, attribute_handles: AttributeRefList) -> None
```

### unpublishInteractionClass

```python
def unpublishInteractionClass(self, class_handle: InteractionClassRef) -> None
```

### unpublishObjectClass

```python
def unpublishObjectClass(self, class_handle: ObjectClassRef) -> None
```

### unpublishObjectClassAttributes

```python
def unpublishObjectClassAttributes(self, class_handle: ObjectClassRef, attributes: AttributeRefList) -> None
```

### unsubscribeInteractionClass

```python
def unsubscribeInteractionClass(self, class_handle: InteractionClassRef) -> None
```

### unsubscribeInteractionClassWithRegions

```python
def unsubscribeInteractionClassWithRegions(self, interaction_class_handle: InteractionClassRef, region_handles: RegionRefList) -> None
```

### unsubscribeObjectClass

```python
def unsubscribeObjectClass(self, class_handle: ObjectClassRef) -> None
```

### unsubscribeObjectClassAttributes

```python
def unsubscribeObjectClassAttributes(self, class_handle: ObjectClassRef, attributes: AttributeRefList) -> None
```

### unsubscribeObjectClassAttributesWithRegions

```python
def unsubscribeObjectClassAttributesWithRegions(self, object_class_handle: ObjectClassRef, attribute_handles: AttributeRefList, region_handles: RegionRefList) -> None
```

### updateAttributeValues

```python
def updateAttributeValues(self, object_handle: ObjectInstanceRef, values: AttributeValueDict, timestamp: float | None=None) -> None
```

### updateAttributeValuesAsync

```python
def updateAttributeValuesAsync(self, object_handle: ObjectInstanceRef, values: AttributeValueDict, timestamp: float | None=None) -> Future[None]
```
