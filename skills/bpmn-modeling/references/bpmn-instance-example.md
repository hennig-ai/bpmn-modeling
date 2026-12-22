# BPMN Instance Example — Invoice Process

## bpmn_model
| bpmn_model_id | name | version | author | creation_date | modification_date | documentation |
|---------------|------|---------|--------|---------------|-------------------|---------------|
| 20251026_1730_56_001 | Simple Invoice Model | 1.0 | AI System | 2025-05-24T10:00:00Z | 2025-05-24T10:00:00Z | Invoice handling with validation, amount-based routing, and error handling |

## bpmn_process
| bpmn_process_id | bpmn_model_id | name | is_executable | documentation |
|-----------------|---------------|------|---------------|---------------|
| 0001 | 20251026_1730_56_001 | Simple Invoice Process | true | Main process for invoice handling |
| 0002 | 20251026_1730_56_001 | Supplier Process | true | Supplier side of the invoice collaboration |

## collaboration
| collaboration_id | bpmn_model_id | name | documentation |
|------------------|---------------|------|---------------|
| 0001 | 20251026_1730_56_001 | Invoice Collaboration | Interaction between the invoice department and the supplier |

## bpmn_element
| bpmn_element_id | name | documentation | element_type |
|-----------------|------|---------------|--------------|
| 0001 | Process Start | Invoice processing starts | event |
| 0002 | Message Start | Alternative start via message | event |
| 0003 | Review Invoice | User reviews the invoice | user_task |
| 0004 | Invoice Validation | Subprocess for validation | subprocess |
| 0005 | Amount Check | Checks invoice amount | gateway |
| 0006 | Auto Process | Automated processing for small amounts | service_task |
| 0007 | Calculate Total | Script to calculate totals | script_task |
| 0008 | Apply Rules | Business rule application | business_rule_task |
| 0009 | External Check | Calls external validation service | call_activity |
| 0010 | Approval Gateway | Merges approval paths | gateway |
| 0011 | Process End | Invoice processing completed | event |
| 0012 | Error End | Process ends with error | event |
| 0013 | Start to Review | Flow from start to review task | sequence_flow |
| 0014 | Message to Review | Flow from message start to review | sequence_flow |
| 0015 | Review to Validation | Flow to validation subprocess | sequence_flow |
| 0016 | Validation to Gateway | Flow to amount check | sequence_flow |
| 0017 | Small Amount Flow | Flow for amounts < 1000 | sequence_flow |
| 0018 | Large Amount Flow | Flow for amounts >= 1000 | sequence_flow |
| 0019 | Auto to Calculate | Flow to calculation | sequence_flow |
| 0020 | Calculate to Rules | Flow to business rules | sequence_flow |
| 0021 | Rules to Merge | Flow to merge gateway | sequence_flow |
| 0022 | External to Merge | Flow from external check | sequence_flow |
| 0023 | Merge to End | Flow to process end | sequence_flow |
| 0024 | Error Flow | Flow to error end | sequence_flow |
| 0025 | Invoice Department | Department handling invoices | pool |
| 0026 | Finance Team | Finance team lane | lane |
| 0027 | Management | Management lane | lane |
| 0028 | Invoice Document | Invoice data object | data_object |
| 0029 | Invoice Archive | Storage for processed invoices | data_store |
| 0030 |  | Important processing information | text_annotation |
| 0031 | Invoice Input | Input invoice data | data_input |
| 0032 | Processed Invoice | Output processed invoice | data_output |
| 0033 | Input Association | Associates input with review task | data_association |
| 0034 | Output Association | Associates output with rule application | data_association |
| 0035 | Note Association | Links annotation to gateway | association |
| 0036 | Status Update | Message flow for status | message_flow |
| 0037 | Timeout Timer | Timer for process timeout | event |
| 0038 | Supplier | External supplier participant | pool |
| 0039 | Supplier Start | Supplier starts sending the invoice | event |
| 0040 | Send Invoice | Supplier transmits the invoice | service_task |
| 0041 | Supplier End | Supplier side completed | event |
| 0042 | Supplier Start to Send | Flow from supplier start to send task | sequence_flow |
| 0043 | Send to Supplier End | Flow from send task to supplier end | sequence_flow |
| 0044 | Invoice Received | Message flow delivering the invoice | message_flow |
| 0045 | Timeout End | Review timed out, invoice processing aborted | event |
| 0046 | Timeout to End | Flow from timeout timer to timeout end | sequence_flow |

## message_definition
| message_definition_id | name | item_id |
|----------------------|------|---------|
| 0001 | Invoice Received Message | item_1 |
| 0002 | Status Update Message | item_2 |

## error_definition
| error_definition_id | name | error_code | structure_id |
|--------------------|------|------------|--------------|
| 0001 | Validation Failed | ERR-001 | struct_1 |

## process_element
| process_element_id | bpmn_process_id | bpmn_element_id |
|-------------------|-----------------|-----------------|
| 0001 | 0001 | 0001 |
| 0002 | 0001 | 0002 |
| 0003 | 0001 | 0003 |
| 0004 | 0001 | 0004 |
| 0005 | 0001 | 0005 |
| 0006 | 0001 | 0006 |
| 0007 | 0001 | 0007 |
| 0008 | 0001 | 0008 |
| 0009 | 0001 | 0009 |
| 0010 | 0001 | 0010 |
| 0011 | 0001 | 0011 |
| 0012 | 0001 | 0012 |
| 0013 | 0001 | 0013 |
| 0014 | 0001 | 0014 |
| 0015 | 0001 | 0015 |
| 0016 | 0001 | 0016 |
| 0017 | 0001 | 0017 |
| 0018 | 0001 | 0018 |
| 0019 | 0001 | 0019 |
| 0020 | 0001 | 0020 |
| 0021 | 0001 | 0021 |
| 0022 | 0001 | 0022 |
| 0023 | 0001 | 0023 |
| 0024 | 0001 | 0024 |
| 0025 | 0001 | 0026 |
| 0026 | 0001 | 0027 |
| 0027 | 0001 | 0028 |
| 0028 | 0001 | 0029 |
| 0029 | 0001 | 0030 |
| 0030 | 0001 | 0031 |
| 0031 | 0001 | 0032 |
| 0032 | 0001 | 0033 |
| 0033 | 0001 | 0034 |
| 0034 | 0001 | 0035 |
| 0035 | 0001 | 0037 |
| 0036 | 0002 | 0039 |
| 0037 | 0002 | 0040 |
| 0038 | 0002 | 0041 |
| 0039 | 0002 | 0042 |
| 0040 | 0002 | 0043 |
| 0041 | 0001 | 0045 |
| 0042 | 0001 | 0046 |

## activity
| activity_id | bpmn_element_id | activity_type | is_multi_instance | loop_type | is_ad_hoc | is_compensation | start_quantity | completion_quantity |
|-------------|-----------------|---------------|-------------------|-----------|-----------|-----------------|----------------|---------------------|
| 0001 | 0003 | task | false | none | false | false | 1 | 1 |
| 0002 | 0004 | subprocess | false | none | false | false | 1 | 1 |
| 0003 | 0006 | task | false | none | false | false | 1 | 1 |
| 0004 | 0007 | task | false | none | false | false | 1 | 1 |
| 0005 | 0008 | task | false | none | false | false | 1 | 1 |
| 0006 | 0009 | call_activity | false | none | false | false | 1 | 1 |
| 0007 | 0040 | task | false | none | false | false | 1 | 1 |

## task
| task_id | activity_id | task_type | implementation |
|---------|-------------|-----------|----------------|
| 0001 | 0001 | user | ##unspecified |
| 0002 | 0003 | service | webservice |
| 0003 | 0004 | script | ##unspecified |
| 0004 | 0005 | business_rule | ##unspecified |
| 0005 | 0007 | service | webservice |

## service_task
| service_task_id | task_id | operation_id | implementation_id |
|-----------------|---------|--------------|-------------------|
| 0001 | 0002 | operation_1 | com.example.InvoiceService |
| 0002 | 0005 | operation_2 | com.example.SupplierService |

## user_task
| user_task_id | task_id | implementation | assignment_expression |
|--------------|---------|----------------|----------------------|
| 0001 | 0001 | webform | ${role == 'finance-clerk'} |

## script_task
| script_task_id | task_id | script | script_format |
|----------------|---------|--------|---------------|
| 0001 | 0003 | total = amount * (1 + taxRate); return total; | javascript |

## business_rule_task
| business_rule_task_id | task_id | implementation | rule_names |
|----------------------|---------|----------------|------------|
| 0001 | 0004 | dmn | invoice_approval_rules,discount_rules |

## subprocess
| subprocess_id | activity_id | is_transaction | triggered_by_event |
|---------------|-------------|----------------|-------------------|
| 0001 | 0002 | false | false |

## call_activity
| call_activity_id | activity_id | bpmn_process_id_reference |
|------------------|-------------|---------------------------|
| 0001 | 0006 | 0001 |

## event
| event_id | bpmn_element_id | event_type | event_definition_type | is_interrupting | attached_to_bpmn_element_id |
|----------|-----------------|------------|----------------------|-----------------|------------------------------|
| 0001 | 0001 | start | none | ##!empty!## | ##!empty!## |
| 0002 | 0002 | start | message | ##!empty!## | ##!empty!## |
| 0003 | 0011 | end | none | ##!empty!## | ##!empty!## |
| 0004 | 0012 | end | error | ##!empty!## | ##!empty!## |
| 0005 | 0037 | boundary | timer | true | 0003 |
| 0006 | 0039 | start | none | ##!empty!## | ##!empty!## |
| 0007 | 0041 | end | none | ##!empty!## | ##!empty!## |
| 0008 | 0045 | end | none | ##!empty!## | ##!empty!## |

## message_event_definition
| message_event_definition_id | event_id | message_definition_id | operation_id |
|----------------------------|----------|----------------------|--------------|
| 0001 | 0002 | 0001 | ##!empty!## |

## timer_event_definition
| timer_event_definition_id | event_id | time_date | time_duration | time_cycle |
|--------------------------|----------|-----------|---------------|------------|
| 0001 | 0005 | ##!empty!## | PT2H | ##!empty!## |

## error_event_definition
| error_event_definition_id | event_id | error_definition_id |
|--------------------------|----------|---------------------|
| 0001 | 0004 | 0001 |

## sequence_flow
| sequence_flow_id | bpmn_element_id | source_bpmn_element_id | target_bpmn_element_id | is_default | condition_expression |
|------------------|-----------------|------------------------|------------------------|------------|---------------------|
| 0001 | 0013 | 0001 | 0003 | false | ##!empty!## |
| 0002 | 0014 | 0002 | 0003 | false | ##!empty!## |
| 0003 | 0015 | 0003 | 0004 | false | ##!empty!## |
| 0004 | 0016 | 0004 | 0005 | false | ##!empty!## |
| 0005 | 0017 | 0005 | 0006 | false | ${amount < 1000} |
| 0006 | 0018 | 0005 | 0009 | true | ##!empty!## |
| 0007 | 0019 | 0006 | 0007 | false | ##!empty!## |
| 0008 | 0020 | 0007 | 0008 | false | ##!empty!## |
| 0009 | 0021 | 0008 | 0010 | false | ##!empty!## |
| 0010 | 0022 | 0009 | 0010 | false | ##!empty!## |
| 0011 | 0023 | 0010 | 0011 | false | ##!empty!## |
| 0012 | 0024 | 0004 | 0012 | false | ${validationFailed} |
| 0013 | 0042 | 0039 | 0040 | false | ##!empty!## |
| 0014 | 0043 | 0040 | 0041 | false | ##!empty!## |
| 0015 | 0046 | 0037 | 0045 | false | ##!empty!## |

## gateway
| gateway_id | bpmn_element_id | gateway_type | gateway_direction | sequence_flow_id |
|------------|-----------------|--------------|-------------------|------------------|
| 0001 | 0005 | exclusive | diverging | 0018 |
| 0002 | 0010 | exclusive | converging | ##!empty!## |

## message_flow
| message_flow_id | bpmn_element_id | collaboration_id | source_bpmn_element_id | target_bpmn_element_id | message_definition_id |
|-----------------|-----------------|------------------|------------------------|------------------------|-----------------------|
| 0001 | 0036 | 0001 | 0003 | 0038 | 0002 |
| 0002 | 0044 | 0001 | 0040 | 0002 | 0001 |

## association
| association_id | bpmn_element_id | source_bpmn_element_id | target_bpmn_element_id | association_direction |
|----------------|-----------------|------------------------|------------------------|-----------------------|
| 0001 | 0035 | 0030 | 0005 | none |

## pool
| pool_id | bpmn_element_id | collaboration_id | bpmn_process_id | is_closed |
|---------|-----------------|------------------|-----------------|-----------|
| 0001 | 0025 | 0001 | 0001 | false |
| 0002 | 0038 | 0001 | 0002 | false |

## lane
| lane_id | bpmn_element_id | pool_id |
|---------|-----------------|---------|
| 0001 | 0026 | 0025 |
| 0002 | 0027 | 0025 |

## lane_element
| lane_element_id | lane_bpmn_element_id | bpmn_element_id |
|-----------------|---------------------|-----------------|
| 0001 | 0026 | 0003 |
| 0002 | 0026 | 0006 |
| 0003 | 0026 | 0007 |
| 0004 | 0026 | 0008 |
| 0005 | 0027 | 0009 |

## data_object
| data_object_id | bpmn_element_id | is_collection | state |
|----------------|-----------------|---------------|-------|
| 0001 | 0028 | false | received |

## data_store
| data_store_id | bpmn_element_id | capacity | is_unlimited |
|---------------|-----------------|----------|--------------|
| 0001 | 0029 | 10000 | false |

## text_annotation
| text_annotation_id | bpmn_element_id | text |
|-------------------|-----------------|------|
| 0001 | 0030 | Check amount threshold: < 1000 = automatic, >= 1000 = manual approval |

## data_input
| data_input_id | bpmn_element_id | name | is_collection |
|---------------|-----------------|------|---------------|
| 0001 | 0031 | Invoice Document | false |

## data_output
| data_output_id | bpmn_element_id | name | is_collection |
|----------------|-----------------|------|---------------|
| 0001 | 0032 | Approved Invoice | false |

## data_association
| data_association_id | bpmn_element_id | source_bpmn_element_id | target_bpmn_element_id | transformation_expression | assignment_expression |
|--------------------|-----------------|------------------------|------------------------|---------------------------|----------------------|
| 0001 | 0033 | 0031 | 0003 | ##!empty!## | ${invoice = input} |
| 0002 | 0034 | 0008 | 0032 | ##!empty!## | ${output = processedInvoice} |
