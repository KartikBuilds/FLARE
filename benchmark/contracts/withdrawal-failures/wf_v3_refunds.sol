// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// VULNERABLE: refundAll() requires every call to succeed; investors array grows without limit.
contract Refunds {
    address[] public investors;
    mapping(address => uint256) public owed;
    function contribute() external payable {
        if (owed[msg.sender] == 0) { investors.push(msg.sender); }
        owed[msg.sender] += msg.value;
    }
    function refundAll() external {
        for (uint256 i = 0; i < investors.length; i++) {
            (bool ok, ) = investors[i].call{value: owed[investors[i]]}("");
            require(ok);
        }
    }
}
