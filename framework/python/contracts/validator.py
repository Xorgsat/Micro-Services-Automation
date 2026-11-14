import re
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass

@dataclass
class ContractViolation:
    rule_id: str
    element_type: str
    element_name: str
    message: str
    is_breaking: bool = True

@dataclass
class ProtoField:
    name: str
    field_type: str
    tag: int
    is_repeated: bool = False

@dataclass
class ProtoMessage:
    name: str
    fields: Dict[int, ProtoField]  # keyed by tag number

@dataclass
class ProtoService:
    name: str
    methods: Dict[str, Tuple[str, str]]  # method_name -> (req_type, resp_type)

class ProtobufContractValidator:
    """Parses and verifies backward compatibility between baseline and candidate Protobuf schemas."""

    @staticmethod
    def parse_proto(content: str) -> Tuple[Dict[str, ProtoMessage], Dict[str, ProtoService]]:
        messages: Dict[str, ProtoMessage] = {}
        services: Dict[str, ProtoService] = {}

        # 1. Parse Messages
        msg_pattern = re.compile(r"message\s+(\w+)\s*\{([^}]+)\}", re.MULTILINE | re.DOTALL)
        for msg_match in msg_pattern.finditer(content):
            msg_name = msg_match.group(1)
            body = msg_match.group(2)
            fields: Dict[int, ProtoField] = {}

            # Field line: [repeated] type name = tag;
            field_pattern = re.compile(r"^\s*(repeated\s+)?(\w+)\s+(\w+)\s*=\s*(\d+)\s*;", re.MULTILINE)
            for f_match in field_pattern.finditer(body):
                is_repeated = bool(f_match.group(1))
                ftype = f_match.group(2)
                fname = f_match.group(3)
                tag = int(f_match.group(4))
                fields[tag] = ProtoField(name=fname, field_type=ftype, tag=tag, is_repeated=is_repeated)

            messages[msg_name] = ProtoMessage(name=msg_name, fields=fields)

        # 2. Parse Services
        svc_pattern = re.compile(r"service\s+(\w+)\s*\{([\s\S]*?)\n\s*\}")
        for svc_match in svc_pattern.finditer(content):
            svc_name = svc_match.group(1)
            body = svc_match.group(2)
            methods: Dict[str, Tuple[str, str]] = {}

            # rpc Method (Req) returns (Resp) {}
            rpc_pattern = re.compile(r"rpc\s+(\w+)\s*\(\s*(\w+)\s*\)\s*returns\s*\(\s*(\w+)\s*\)")
            for rpc_match in rpc_pattern.finditer(body):
                mname = rpc_match.group(1)
                req = rpc_match.group(2)
                resp = rpc_match.group(3)
                methods[mname] = (req, resp)

            services[svc_name] = ProtoService(name=svc_name, methods=methods)

        return messages, services

    @classmethod
    def compare(cls, baseline_content: str, candidate_content: str) -> List[ContractViolation]:
        violations: List[ContractViolation] = []
        base_msgs, base_svcs = cls.parse_proto(baseline_content)
        cand_msgs, cand_svcs = cls.parse_proto(candidate_content)

        # Check Services and Methods
        for sname, base_svc in base_svcs.items():
            if sname not in cand_svcs:
                violations.append(ContractViolation(
                    rule_id="RULE-06",
                    element_type="Service",
                    element_name=sname,
                    message=f"Service '{sname}' was removed in candidate schema."
                ))
                continue

            cand_svc = cand_svcs[sname]
            for mname, (req, resp) in base_svc.methods.items():
                if mname not in cand_svc.methods:
                    violations.append(ContractViolation(
                        rule_id="RULE-04",
                        element_type="RPC Method",
                        element_name=f"{sname}.{mname}",
                        message=f"RPC method '{sname}.{mname}' was deleted in candidate schema."
                    ))
                else:
                    creq, cresp = cand_svc.methods[mname]
                    if creq != req:
                        violations.append(ContractViolation(
                            rule_id="RULE-04",
                            element_type="RPC Method Signature",
                            element_name=f"{sname}.{mname}",
                            message=f"Request type changed from '{req}' to '{creq}'."
                        ))
                    if cresp != resp:
                        violations.append(ContractViolation(
                            rule_id="RULE-04",
                            element_type="RPC Method Signature",
                            element_name=f"{sname}.{mname}",
                            message=f"Response type changed from '{resp}' to '{cresp}'."
                        ))

        # Check Messages and Fields
        for mname, base_msg in base_msgs.items():
            if mname not in cand_msgs:
                violations.append(ContractViolation(
                    rule_id="RULE-03",
                    element_type="Message",
                    element_name=mname,
                    message=f"Message '{mname}' was deleted in candidate schema."
                ))
                continue

            cand_msg = cand_msgs[mname]

            # 1. Check if existing tags are preserved
            for tag, base_field in base_msg.fields.items():
                if tag not in cand_msg.fields:
                    violations.append(ContractViolation(
                        rule_id="RULE-03",
                        element_type="Field",
                        element_name=f"{mname}.{base_field.name}",
                        message=f"Field '{base_field.name}' with tag {tag} was deleted from message '{mname}'."
                    ))
                else:
                    cand_field = cand_msg.fields[tag]
                    # Check field name renumbering
                    if cand_field.name != base_field.name:
                        violations.append(ContractViolation(
                            rule_id="RULE-01",
                            element_type="Field Tag",
                            element_name=f"{mname}.{cand_field.name}",
                            message=f"Tag {tag} remapped from '{base_field.name}' to '{cand_field.name}'."
                        ))
                    # Check field type incompatibility
                    if cand_field.field_type != base_field.field_type:
                        violations.append(ContractViolation(
                            rule_id="RULE-02",
                            element_type="Field Type",
                            element_name=f"{mname}.{base_field.name}",
                            message=f"Field '{base_field.name}' type changed incompatibly from '{base_field.field_type}' to '{cand_field.field_type}'."
                        ))
                    # Check repeated rule
                    if cand_field.is_repeated != base_field.is_repeated:
                        violations.append(ContractViolation(
                            rule_id="RULE-07",
                            element_type="Field Cardinality",
                            element_name=f"{mname}.{base_field.name}",
                            message=f"Field '{base_field.name}' cardinality changed (repeated={cand_field.is_repeated})."
                        ))

        return violations
