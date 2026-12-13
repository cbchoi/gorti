# Go API

Import `github.com/cbchoi/gorti/rti/pkg/federate`. This index lists package functions and the methods of Connection and Federate in 1.0.0. See the [Go package](https://github.com/cbchoi/gorti/tree/1.0.0/rti/pkg/federate) for option types and method comments.

Use [Connect](#connect), then [JoinFederation](#joinfederation). Read [Events](#events) while the federate is joined. Once the publisher declares the class, send a receive-order interaction with a nil timestamp:

```go
err := fed.SendInteraction(ctx, "HLAinteractionRoot.Job", params, nil)
if err != nil {
    return err
}
return fed.FlushLocalLRC(ctx)
```

Here `params` maps FOM parameter names to encoded bytes. A [flush](#flushlocallrc) waits for queued operations to be acknowledged by the server. It does not wait for another federate's callback. See [LocalLRC](local-lrc.md) and the [connection example](user-guide.md).

## Package functions

### CallbackReportingProfile

```go
func CallbackReportingProfile() string
```

### Connect

```go
func Connect(ctx context.Context, addr string) (*Connection, error)
```

### ConnectWithOptions

```go
func ConnectWithOptions(ctx context.Context, addr string, opts ConnectOptions) (*Connection, error)
```

### LoadMIMModule

```go
func LoadMIMModule(path string) (*FOMModule, error)
```

### WrapGRPCClientConn

```go
func WrapGRPCClientConn(cc *grpc.ClientConn) *Connection
```

## Connection

### Close

```go
func (c *Connection) Close() error
```

### CreateFederation

```go
func (c *Connection) CreateFederation(ctx context.Context, spec FederationSpec) (FederationCreation, error)
```

### DestroyFederation

```go
func (c *Connection) DestroyFederation(ctx context.Context, federationName string) error
```

### JoinFederation

```go
func (c *Connection) JoinFederation(ctx context.Context, spec FederationSpec, federateName string) (*Federate, error)
```

### ListFederations

```go
func (c *Connection) ListFederations(ctx context.Context) ([]FederationSummary, error)
```

### ResolveFederationHost

```go
func (c *Connection) ResolveFederationHost(ctx context.Context, federationName string, opts ConnectOptions) (*Connection, error)
```

## Federate

### AbortFederationRestore

```go
func (f *Federate) AbortFederationRestore(ctx context.Context) error
```

### AbortFederationSave

```go
func (f *Federate) AbortFederationSave(ctx context.Context) error
```

### AssociateRegionsForUpdates

```go
func (f *Federate) AssociateRegionsForUpdates(ctx context.Context, obj uint64, bindings []AttributeRegions) error
```

### AttributeHandle

```go
func (f *Federate) AttributeHandle(classHandle uint64, attributeName string) (uint64, bool)
```

### AttributeOwnershipAcquisition

```go
func (f *Federate) AttributeOwnershipAcquisition(ctx context.Context, obj uint64, attrs []uint64, tag []byte) error
```

### AttributeOwnershipAcquisitionIfAvailable

```go
func (f *Federate) AttributeOwnershipAcquisitionIfAvailable(ctx context.Context, obj uint64, attrs []uint64) error
```

### AttributeOwnershipDivestitureIfWanted

```go
func (f *Federate) AttributeOwnershipDivestitureIfWanted(ctx context.Context, obj uint64, attrs []uint64) ([]uint64, error)
```

### AttributeOwnershipReleaseDenied

```go
func (f *Federate) AttributeOwnershipReleaseDenied(ctx context.Context, obj uint64, attrs []uint64) error
```

### AwaitLocalLRC

```go
func (f *Federate) AwaitLocalLRC(ctx context.Context, sequence uint64) error
```

### CallbackEpoch

```go
func (f *Federate) CallbackEpoch() uint64
```

### CallbackInvocationEntrySupported

```go
func (f *Federate) CallbackInvocationEntrySupported() bool
```

### CallbackReportTransportStats

```go
func (f *Federate) CallbackReportTransportStats() CallbackReportTransportStats
```

### CancelAttributeOwnershipAcquisition

```go
func (f *Federate) CancelAttributeOwnershipAcquisition(ctx context.Context, obj uint64, attrs []uint64) error
```

### CancelNegotiatedAttributeOwnershipDivestiture

```go
func (f *Federate) CancelNegotiatedAttributeOwnershipDivestiture(ctx context.Context, obj uint64, attrs []uint64) error
```

### ChangeAttributeOrderType

```go
func (f *Federate) ChangeAttributeOrderType(ctx context.Context, object uint64, attrs []uint64, order OrderType) error
```

### ChangeAttributeTransportationType

```go
func (f *Federate) ChangeAttributeTransportationType(ctx context.Context, obj uint64, attrs []uint64, tt TransportType) error
```

### ChangeInteractionOrderType

```go
func (f *Federate) ChangeInteractionOrderType(ctx context.Context, class uint64, order OrderType) error
```

### ChangeInteractionTransportationType

```go
func (f *Federate) ChangeInteractionTransportationType(ctx context.Context, cls uint64, tt TransportType) error
```

### CommitRegionModifications

```go
func (f *Federate) CommitRegionModifications(ctx context.Context, regions []uint64) error
```

### ConfirmDivestiture

```go
func (f *Federate) ConfirmDivestiture(ctx context.Context, obj uint64, attrs []uint64, tag []byte) error
```

### ConfirmedObjectTransportStats

```go
func (f *Federate) ConfirmedObjectTransportStats() InteractionTransportStats
```

### CreateRegion

```go
func (f *Federate) CreateRegion(ctx context.Context, space uint64, dimensions []uint64) (uint64, error)
```

### CurrentHandle

```go
func (f *Federate) CurrentHandle() uint64
```

### DeleteObjectInstance

```go
func (f *Federate) DeleteObjectInstance(ctx context.Context, obj uint64, tag []byte, ts *float64) error
```

### DeleteObjectInstanceValue

```go
func (f *Federate) DeleteObjectInstanceValue(ctx context.Context, object uint64, value *logicaltime.Time, options MessageOptions) error
```

### DeleteObjectInstanceWithOptions

```go
func (f *Federate) DeleteObjectInstanceWithOptions(ctx context.Context, object uint64, ts *float64, options MessageOptions) error
```

### DeleteRegion

```go
func (f *Federate) DeleteRegion(ctx context.Context, region uint64) error
```

### DimensionHandle

```go
func (f *Federate) DimensionHandle(name string) (uint64, bool)
```

### DimensionName

```go
func (f *Federate) DimensionName(handle uint64) (string, bool)
```

### DimensionUpperBound

```go
func (f *Federate) DimensionUpperBound(handle uint64) (uint64, bool)
```

### DisableAsynchronousDelivery

```go
func (f *Federate) DisableAsynchronousDelivery(ctx context.Context) error
```

### DisableTimeConstrained

```go
func (f *Federate) DisableTimeConstrained(ctx context.Context) error
```

### DisableTimeRegulation

```go
func (f *Federate) DisableTimeRegulation(ctx context.Context) error
```

### DispatchEvent

```go
func (f *Federate) DispatchEvent(ctx context.Context, event Event, callback func(Event) error) (callbackErr, reportErr error)
```

### EnableAsynchronousDelivery

```go
func (f *Federate) EnableAsynchronousDelivery(ctx context.Context) error
```

### EnableOwnershipCallbackReceipts

```go
func (f *Federate) EnableOwnershipCallbackReceipts(ctx context.Context) error
```

### EnableTimeConstrained

```go
func (f *Federate) EnableTimeConstrained(ctx context.Context) error
```

### EnableTimeRegulation

```go
func (f *Federate) EnableTimeRegulation(ctx context.Context, lookahead float64) error
```

### EnableTimeRegulationValue

```go
func (f *Federate) EnableTimeRegulationValue(ctx context.Context, lookahead logicaltime.Interval) error
```

### EnumerateMOMInstances

```go
func (f *Federate) EnumerateMOMInstances(ctx context.Context) ([]MOMInstance, error)
```

### Events

```go
func (f *Federate) Events() <-chan Event
```

### FederateRestoreComplete

```go
func (f *Federate) FederateRestoreComplete(ctx context.Context) error
```

### FederateRestoreNotComplete

```go
func (f *Federate) FederateRestoreNotComplete(ctx context.Context) error
```

### FederateSaveBegun

```go
func (f *Federate) FederateSaveBegun(ctx context.Context) error
```

### FederateSaveComplete

```go
func (f *Federate) FederateSaveComplete(ctx context.Context) error
```

### FederateSaveNotComplete

```go
func (f *Federate) FederateSaveNotComplete(ctx context.Context) error
```

### FlushCallbackInvocationReports

```go
func (f *Federate) FlushCallbackInvocationReports(ctx context.Context) error
```

### FlushLocalLRC

```go
func (f *Federate) FlushLocalLRC(ctx context.Context) error
```

### FlushOwnershipCallbackReceipts

```go
func (f *Federate) FlushOwnershipCallbackReceipts(ctx context.Context) error
```

### FlushQueueRequest

```go
func (f *Federate) FlushQueueRequest(ctx context.Context, t float64) error
```

### FlushQueueRequestValue

```go
func (f *Federate) FlushQueueRequestValue(ctx context.Context, t logicaltime.Time) error
```

### FOMRevision

```go
func (f *Federate) FOMRevision() uint64
```

### GetAttributeHandle

```go
func (f *Federate) GetAttributeHandle(ctx context.Context, class uint64, name string) (uint64, error)
```

### GetAttributeName

```go
func (f *Federate) GetAttributeName(ctx context.Context, class, attr uint64) (string, error)
```

### GetAutomaticResignDirective

```go
func (f *Federate) GetAutomaticResignDirective(ctx context.Context) (ResignAction, error)
```

### GetAvailableDimensionsForClassAttribute

```go
func (f *Federate) GetAvailableDimensionsForClassAttribute(ctx context.Context, classHandle, attributeHandle uint64) ([]uint64, error)
```

### GetAvailableDimensionsForInteractionClass

```go
func (f *Federate) GetAvailableDimensionsForInteractionClass(ctx context.Context, classHandle uint64) ([]uint64, error)
```

### GetDimensionHandle

```go
func (f *Federate) GetDimensionHandle(ctx context.Context, name string) (uint64, error)
```

### GetDimensionHandleSet

```go
func (f *Federate) GetDimensionHandleSet(ctx context.Context, regionHandle uint64) ([]uint64, error)
```

### GetDimensionName

```go
func (f *Federate) GetDimensionName(ctx context.Context, h uint64) (string, error)
```

### GetDimensionUpperBound

```go
func (f *Federate) GetDimensionUpperBound(ctx context.Context, h uint64) (uint64, error)
```

### GetInteractionClassHandle

```go
func (f *Federate) GetInteractionClassHandle(ctx context.Context, name string) (uint64, error)
```

### GetInteractionClassName

```go
func (f *Federate) GetInteractionClassName(ctx context.Context, h uint64) (string, error)
```

### GetKnownObjectClassHandle

```go
func (f *Federate) GetKnownObjectClassHandle(ctx context.Context, objectHandle uint64) (uint64, error)
```

### GetObjectClassHandle

```go
func (f *Federate) GetObjectClassHandle(ctx context.Context, name string) (uint64, error)
```

### GetObjectClassName

```go
func (f *Federate) GetObjectClassName(ctx context.Context, h uint64) (string, error)
```

### GetObjectInstanceHandle

```go
func (f *Federate) GetObjectInstanceHandle(ctx context.Context, name string) (uint64, error)
```

### GetObjectInstanceName

```go
func (f *Federate) GetObjectInstanceName(ctx context.Context, objectHandle uint64) (string, error)
```

### GetOrderName

```go
func (f *Federate) GetOrderName(ctx context.Context, order OrderType) (string, error)
```

### GetOrderType

```go
func (f *Federate) GetOrderType(ctx context.Context, name string) (OrderType, error)
```

### GetParameterHandle

```go
func (f *Federate) GetParameterHandle(ctx context.Context, class uint64, name string) (uint64, error)
```

### GetParameterName

```go
func (f *Federate) GetParameterName(ctx context.Context, class, param uint64) (string, error)
```

### GetTransportationName

```go
func (f *Federate) GetTransportationName(ctx context.Context, transport TransportType) (string, error)
```

### GetTransportationType

```go
func (f *Federate) GetTransportationType(ctx context.Context, name string) (TransportType, error)
```

### GetUpdateRateValue

```go
func (f *Federate) GetUpdateRateValue(ctx context.Context, designator string) (float64, error)
```

### GetUpdateRateValueForAttribute

```go
func (f *Federate) GetUpdateRateValueForAttribute(ctx context.Context, objectHandle, attributeHandle uint64) (float64, error)
```

### Handle

```go
func (f *Federate) Handle() uint64
```

### InteractionClassHandle

```go
func (f *Federate) InteractionClassHandle(className string) (uint64, bool)
```

### InteractionTransportStats

```go
func (f *Federate) InteractionTransportStats() InteractionTransportStats
```

### IsAttributeOwnedByFederate

```go
func (f *Federate) IsAttributeOwnedByFederate(ctx context.Context, obj, attr uint64) (bool, error)
```

### ListFederationMembers

```go
func (f *Federate) ListFederationMembers(ctx context.Context) ([]FederationMember, error)
```

### LocalDeleteObjectInstance

```go
func (f *Federate) LocalDeleteObjectInstance(ctx context.Context, obj uint64) error
```

### LocalLRCStats

```go
func (f *Federate) LocalLRCStats() LocalLRCStats
```

### LogicalTimeImplementationName

```go
func (f *Federate) LogicalTimeImplementationName() string
```

### LookupDimension

```go
func (f *Federate) LookupDimension(ctx context.Context, space uint64, name string) (uint64, error)
```

### LookupRoutingSpace

```go
func (f *Federate) LookupRoutingSpace(ctx context.Context, name string) (uint64, error)
```

### ModifyLookahead

```go
func (f *Federate) ModifyLookahead(ctx context.Context, lookahead float64) error
```

### ModifyLookaheadValue

```go
func (f *Federate) ModifyLookaheadValue(ctx context.Context, lookahead logicaltime.Interval) error
```

### Name

```go
func (f *Federate) Name() string
```

### NegotiatedAttributeOwnershipDivestiture

```go
func (f *Federate) NegotiatedAttributeOwnershipDivestiture(ctx context.Context, obj uint64, attrs []uint64, tag []byte) error
```

### NextMessageRequest

```go
func (f *Federate) NextMessageRequest(ctx context.Context, t float64) error
```

### NextMessageRequestAvailable

```go
func (f *Federate) NextMessageRequestAvailable(ctx context.Context, t float64) error
```

### NextMessageRequestAvailableValue

```go
func (f *Federate) NextMessageRequestAvailableValue(ctx context.Context, t logicaltime.Time) error
```

### NextMessageRequestValue

```go
func (f *Federate) NextMessageRequestValue(ctx context.Context, t logicaltime.Time) error
```

### NextRetractionHandle

```go
func (f *Federate) NextRetractionHandle() (uint64, bool)
```

### NormalizeFederateHandle

```go
func (f *Federate) NormalizeFederateHandle(ctx context.Context, target uint64) (uint64, error)
```

### NormalizeServiceGroup

```go
func (f *Federate) NormalizeServiceGroup(ctx context.Context, group uint32) (uint64, error)
```

### ObjectClassHandle

```go
func (f *Federate) ObjectClassHandle(className string) (uint64, bool)
```

### ParameterHandle

```go
func (f *Federate) ParameterHandle(classHandle uint64, parameterName string) (uint64, bool)
```

### PublishInteractionClass

```go
func (f *Federate) PublishInteractionClass(ctx context.Context, className string) error
```

### PublishObjectClassAttributes

```go
func (f *Federate) PublishObjectClassAttributes(ctx context.Context, className string, attributeNames []string) error
```

### QueryAttributeOwnership

```go
func (f *Federate) QueryAttributeOwnership(ctx context.Context, obj, attr uint64) (uint64, bool, error)
```

### QueryAttributeTransportationType

```go
func (f *Federate) QueryAttributeTransportationType(ctx context.Context, obj, attr uint64) (TransportType, error)
```

### QueryBounds

```go
func (f *Federate) QueryBounds(ctx context.Context, region, dimension uint64) (lower, upper uint64, found bool, err error)
```

### QueryFederateAttributes

```go
func (f *Federate) QueryFederateAttributes(ctx context.Context, target uint64) (MOMFederateAttributes, error)
```

### QueryFederationAttributes

```go
func (f *Federate) QueryFederationAttributes(ctx context.Context) (MOMFederationAttributes, error)
```

### QueryFederationRestoreStatus

```go
func (f *Federate) QueryFederationRestoreStatus(ctx context.Context) (RestoreStatusResponse, error)
```

### QueryFederationSaveStatus

```go
func (f *Federate) QueryFederationSaveStatus(ctx context.Context) (SaveStatusResponse, error)
```

### QueryGALTValue

```go
func (f *Federate) QueryGALTValue(ctx context.Context) (logicaltime.Time, bool, error)
```

### QueryInteractionTransportationType

```go
func (f *Federate) QueryInteractionTransportationType(ctx context.Context, target, class uint64) (TransportType, error)
```

### QueryLBTS

```go
func (f *Federate) QueryLBTS(ctx context.Context) (lbts float64, finite bool, err error)
```

### QueryLBTSValue

```go
func (f *Federate) QueryLBTSValue(ctx context.Context) (logicaltime.Time, bool, error)
```

### QueryLITSValue

```go
func (f *Federate) QueryLITSValue(ctx context.Context) (logicaltime.Time, bool, error)
```

### QueryLogicalTime

```go
func (f *Federate) QueryLogicalTime(ctx context.Context) (float64, error)
```

### QueryLogicalTimeValue

```go
func (f *Federate) QueryLogicalTimeValue(ctx context.Context) (logicaltime.Time, error)
```

### QueryLookahead

```go
func (f *Federate) QueryLookahead(ctx context.Context) (float64, error)
```

### QueryLookaheadValue

```go
func (f *Federate) QueryLookaheadValue(ctx context.Context) (logicaltime.Interval, error)
```

### QueryRestoreState

```go
func (f *Federate) QueryRestoreState(ctx context.Context, label string) (RestoreState, error)
```

### QuerySaveState

```go
func (f *Federate) QuerySaveState(ctx context.Context, label string) (SaveState, error)
```

### QueueAttributeValuesByHandle

```go
func (f *Federate) QueueAttributeValuesByHandle(ctx context.Context, objectHandle uint64, attributes map[uint64][]byte) (uint64, error)
```

### QueueInteractionByHandle

```go
func (f *Federate) QueueInteractionByHandle(ctx context.Context, classHandle uint64, parameters map[uint64][]byte) (uint64, error)
```

### RefreshFOM

```go
func (f *Federate) RefreshFOM(ctx context.Context) error
```

### RegisterFederationSynchronizationPoint

```go
func (f *Federate) RegisterFederationSynchronizationPoint(ctx context.Context, label string, tag []byte, requiredFederates []uint64) error
```

### RegisterObjectInstance

```go
func (f *Federate) RegisterObjectInstance(ctx context.Context, className, objectName string) (uint64, error)
```

### RegisterObjectInstanceWithRegions

```go
func (f *Federate) RegisterObjectInstanceWithRegions(ctx context.Context, cls uint64, bindings []AttributeRegions, objectName string) (uint64, error)
```

### ReinitializeLocalLRC

```go
func (f *Federate) ReinitializeLocalLRC(ctx context.Context) error
```

### ReleaseMultipleObjectInstanceNames

```go
func (f *Federate) ReleaseMultipleObjectInstanceNames(ctx context.Context, names []string) error
```

### ReleaseObjectInstanceName

```go
func (f *Federate) ReleaseObjectInstanceName(ctx context.Context, name string) error
```

### ReportCallbackEntry

```go
func (f *Federate) ReportCallbackEntry(ctx context.Context, event Event) error
```

### ReportCallbackInvocation

```go
func (f *Federate) ReportCallbackInvocation(ctx context.Context, event Event, success bool, exception string) error
```

### ReportOwnershipCallbackInvocation

```go
func (f *Federate) ReportOwnershipCallbackInvocation(ctx context.Context, event Event) error
```

### RequestAttributeTransportationTypeChange

```go
func (f *Federate) RequestAttributeTransportationTypeChange(ctx context.Context, obj uint64, attrs []uint64, transport TransportType) error
```

### RequestAttributeValueUpdate

```go
func (f *Federate) RequestAttributeValueUpdate(ctx context.Context, obj uint64, attrs []uint64, tag []byte) error
```

### RequestAttributeValueUpdateWithRegions

```go
func (f *Federate) RequestAttributeValueUpdateWithRegions(ctx context.Context, cls uint64, attributes, regions []uint64, tag []byte) error
```

### RequestClassAttributeValueUpdate

```go
func (f *Federate) RequestClassAttributeValueUpdate(ctx context.Context, cls uint64, attrs []uint64, tag []byte) error
```

### RequestFederationRestore

```go
func (f *Federate) RequestFederationRestore(ctx context.Context, label string) error
```

### RequestFederationRestoreFromGeneration

```go
func (f *Federate) RequestFederationRestoreFromGeneration(ctx context.Context, label string, generation uint64) error
```

### RequestFederationSave

```go
func (f *Federate) RequestFederationSave(ctx context.Context, label string, saveTime *float64) error
```

### RequestFederationSaveValue

```go
func (f *Federate) RequestFederationSaveValue(ctx context.Context, label string, value *logicaltime.Time) error
```

### RequestInteractionTransportationTypeChange

```go
func (f *Federate) RequestInteractionTransportationTypeChange(ctx context.Context, class uint64, transport TransportType) error
```

### ReserveMultipleObjectInstanceNames

```go
func (f *Federate) ReserveMultipleObjectInstanceNames(ctx context.Context, names []string) error
```

### ReserveObjectInstanceName

```go
func (f *Federate) ReserveObjectInstanceName(ctx context.Context, objectName string) error
```

### Resign

```go
func (f *Federate) Resign(ctx context.Context) error
```

### ResignWithAction

```go
func (f *Federate) ResignWithAction(ctx context.Context, action ResignAction) error
```

### Retract

```go
func (f *Federate) Retract(ctx context.Context, handle uint64) error
```

### RetryOwnershipCallbacks

```go
func (f *Federate) RetryOwnershipCallbacks(ctx context.Context) error
```

### SelectedMIM

```go
func (f *Federate) SelectedMIM(ctx context.Context) (*FOMModule, error)
```

### SendInteraction

```go
func (f *Federate) SendInteraction(ctx context.Context, className string, parameters map[string][]byte, timestamp *float64) error
```

### SendInteractionByHandle

```go
func (f *Federate) SendInteractionByHandle(ctx context.Context, classHandle uint64, parameters map[uint64][]byte, timestamp *float64) error
```

### SendInteractionByHandleConfirmed

```go
func (f *Federate) SendInteractionByHandleConfirmed(ctx context.Context, classHandle uint64, parameters map[uint64][]byte, timestamp *float64) error
```

### SendInteractionByHandleValue

```go
func (f *Federate) SendInteractionByHandleValue(ctx context.Context, class uint64, parameters map[uint64][]byte, value *logicaltime.Time, options MessageOptions) error
```

### SendInteractionByHandleWithOptions

```go
func (f *Federate) SendInteractionByHandleWithOptions(ctx context.Context, class uint64, params map[uint64][]byte, ts *float64, options MessageOptions) error
```

### SendInteractionConfirmed

```go
func (f *Federate) SendInteractionConfirmed(ctx context.Context, className string, parameters map[string][]byte, timestamp *float64) error
```

### SendInteractionValue

```go
func (f *Federate) SendInteractionValue(ctx context.Context, class string, parameters map[string][]byte, value *logicaltime.Time, options MessageOptions) error
```

### SendInteractionWithRegions

```go
func (f *Federate) SendInteractionWithRegions(ctx context.Context, cls uint64, parameters map[uint64][]byte, regions []uint64, timestamp *float64) error
```

### SendInteractionWithRegionsOptions

```go
func (f *Federate) SendInteractionWithRegionsOptions(ctx context.Context, class uint64, params map[uint64][]byte, regions []uint64, ts *float64, options MessageOptions) error
```

### SendInteractionWithRegionsValue

```go
func (f *Federate) SendInteractionWithRegionsValue(ctx context.Context, class uint64, parameters map[uint64][]byte, regions []uint64, value *logicaltime.Time, options MessageOptions) error
```

### SetAdvisorySwitch

```go
func (f *Federate) SetAdvisorySwitch(ctx context.Context, kind AdvisorySwitchKind, enabled bool) error
```

### SetAutomaticResignDirective

```go
func (f *Federate) SetAutomaticResignDirective(ctx context.Context, action ResignAction) error
```

### SetRangeBounds

```go
func (f *Federate) SetRangeBounds(ctx context.Context, region, dimension uint64, lower, upper uint64) error
```

### SubscribeInteractionClass

```go
func (f *Federate) SubscribeInteractionClass(ctx context.Context, className string) error
```

### SubscribeInteractionClassWithOptions

```go
func (f *Federate) SubscribeInteractionClassWithOptions(ctx context.Context, className string, active bool) error
```

### SubscribeInteractionClassWithRegions

```go
func (f *Federate) SubscribeInteractionClassWithRegions(ctx context.Context, cls uint64, regions []uint64) error
```

### SubscribeObjectClassAttributes

```go
func (f *Federate) SubscribeObjectClassAttributes(ctx context.Context, className string, attributeNames []string) error
```

### SubscribeObjectClassAttributesWithOptions

```go
func (f *Federate) SubscribeObjectClassAttributesWithOptions(ctx context.Context, className string, attributeNames []string, options SubscriptionOptions) error
```

### SubscribeObjectClassAttributesWithRegions

```go
func (f *Federate) SubscribeObjectClassAttributesWithRegions(ctx context.Context, cls uint64, attributes, regions []uint64) error
```

### SynchronizationPointAchieved

```go
func (f *Federate) SynchronizationPointAchieved(ctx context.Context, label string, successfully bool) error
```

### TimeAdvanceRequest

```go
func (f *Federate) TimeAdvanceRequest(ctx context.Context, t float64) error
```

### TimeAdvanceRequestAvailable

```go
func (f *Federate) TimeAdvanceRequestAvailable(ctx context.Context, t float64) error
```

### TimeAdvanceRequestAvailableValue

```go
func (f *Federate) TimeAdvanceRequestAvailableValue(ctx context.Context, t logicaltime.Time) error
```

### TimeAdvanceRequestValue

```go
func (f *Federate) TimeAdvanceRequestValue(ctx context.Context, t logicaltime.Time) error
```

### UnassociateRegionsForUpdates

```go
func (f *Federate) UnassociateRegionsForUpdates(ctx context.Context, obj uint64, bindings []AttributeRegions) error
```

### UnconditionalAttributeOwnershipDivestiture

```go
func (f *Federate) UnconditionalAttributeOwnershipDivestiture(ctx context.Context, obj uint64, attrs []uint64) error
```

### UnpublishInteractionClass

```go
func (f *Federate) UnpublishInteractionClass(ctx context.Context, class string) error
```

### UnpublishInteractionClassByHandle

```go
func (f *Federate) UnpublishInteractionClassByHandle(ctx context.Context, class uint64) error
```

### UnpublishObjectClass

```go
func (f *Federate) UnpublishObjectClass(ctx context.Context, class string) error
```

### UnpublishObjectClassAttributes

```go
func (f *Federate) UnpublishObjectClassAttributes(ctx context.Context, class string, attrs []string) error
```

### UnpublishObjectClassAttributesByHandle

```go
func (f *Federate) UnpublishObjectClassAttributesByHandle(ctx context.Context, class uint64, attrs []uint64) error
```

### UnpublishObjectClassAttributeSet

```go
func (f *Federate) UnpublishObjectClassAttributeSet(ctx context.Context, class string, attrs []string) error
```

### UnpublishObjectClassAttributeSetByHandle

```go
func (f *Federate) UnpublishObjectClassAttributeSetByHandle(ctx context.Context, class uint64, attrs []uint64) error
```

### UnpublishObjectClassByHandle

```go
func (f *Federate) UnpublishObjectClassByHandle(ctx context.Context, class uint64) error
```

### UnsubscribeInteractionClass

```go
func (f *Federate) UnsubscribeInteractionClass(ctx context.Context, class string) error
```

### UnsubscribeInteractionClassByHandle

```go
func (f *Federate) UnsubscribeInteractionClassByHandle(ctx context.Context, class uint64) error
```

### UnsubscribeInteractionClassWithRegions

```go
func (f *Federate) UnsubscribeInteractionClassWithRegions(ctx context.Context, cls uint64, regions []uint64) error
```

### UnsubscribeObjectClass

```go
func (f *Federate) UnsubscribeObjectClass(ctx context.Context, class string) error
```

### UnsubscribeObjectClassAttributes

```go
func (f *Federate) UnsubscribeObjectClassAttributes(ctx context.Context, class string, attrs []string) error
```

### UnsubscribeObjectClassAttributesByHandle

```go
func (f *Federate) UnsubscribeObjectClassAttributesByHandle(ctx context.Context, class uint64, attrs []uint64) error
```

### UnsubscribeObjectClassAttributeSet

```go
func (f *Federate) UnsubscribeObjectClassAttributeSet(ctx context.Context, class string, attrs []string) error
```

### UnsubscribeObjectClassAttributeSetByHandle

```go
func (f *Federate) UnsubscribeObjectClassAttributeSetByHandle(ctx context.Context, class uint64, attrs []uint64) error
```

### UnsubscribeObjectClassAttributesWithRegions

```go
func (f *Federate) UnsubscribeObjectClassAttributesWithRegions(ctx context.Context, cls uint64, attributes, regions []uint64) error
```

### UnsubscribeObjectClassByHandle

```go
func (f *Federate) UnsubscribeObjectClassByHandle(ctx context.Context, class uint64) error
```

### UpdateAttributes

```go
func (f *Federate) UpdateAttributes(ctx context.Context, objectHandle uint64, attributes map[string][]byte, timestamp *float64) error
```

### UpdateAttributesConfirmed

```go
func (f *Federate) UpdateAttributesConfirmed(ctx context.Context, objectHandle uint64, attributes map[string][]byte, timestamp *float64) error
```

### UpdateAttributeValues

```go
func (f *Federate) UpdateAttributeValues(ctx context.Context, objectHandle uint64, attributes map[string][]byte, timestamp *float64) error
```

### UpdateAttributeValuesByHandle

```go
func (f *Federate) UpdateAttributeValuesByHandle(ctx context.Context, objectHandle uint64, attributes map[uint64][]byte, timestamp *float64) error
```

### UpdateAttributeValuesByHandleConfirmed

```go
func (f *Federate) UpdateAttributeValuesByHandleConfirmed(ctx context.Context, objectHandle uint64, attributes map[uint64][]byte, timestamp *float64) error
```

### UpdateAttributeValuesByHandleValue

```go
func (f *Federate) UpdateAttributeValuesByHandleValue(ctx context.Context, object uint64, attributes map[uint64][]byte, value *logicaltime.Time, options MessageOptions) error
```

### UpdateAttributeValuesByHandleWithOptions

```go
func (f *Federate) UpdateAttributeValuesByHandleWithOptions(ctx context.Context, object uint64, attrs map[uint64][]byte, ts *float64, options MessageOptions) error
```

### UpdateAttributeValuesConfirmed

```go
func (f *Federate) UpdateAttributeValuesConfirmed(ctx context.Context, objectHandle uint64, attributes map[string][]byte, timestamp *float64) error
```

### UpdateAttributeValuesValue

```go
func (f *Federate) UpdateAttributeValuesValue(ctx context.Context, object uint64, attributes map[string][]byte, value *logicaltime.Time, options MessageOptions) error
```
